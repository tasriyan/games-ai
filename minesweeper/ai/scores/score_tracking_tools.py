from typing import Type
from pydantic import BaseModel, Field
from langchain.tools import BaseTool
from business_logic.hall_of_fame import HallOfFame
import logging

logger = logging.getLogger(__name__)


class CheckHighScoreInput(BaseModel):
    """Input for checking high scores - simplified to single string input"""
    input_data: str = Field(description="JSON string with time_seconds, difficulty, and optional player_name")


class GetBestTimeInput(BaseModel):
    """Input for getting best time"""
    difficulty: str = Field(description="The difficulty level to get best time for")


class HallOfFameTool(BaseTool):
    """
    LangChain tool for hall of fame operations
    Allows AI agent to check and record high scores
    """

    name: str = "hall_of_fame"
    description: str = """Use this tool to check if a game time is a new high score record and record it.
    
    Input should be a JSON string like: {"time_seconds": 14, "difficulty": "9x9 (10 mines)", "player_name": "Player"}
    
    This tool will:
    - Check if the time is a new record for that difficulty level
    - Automatically record new high scores
    - Return whether it's a new record or not
    
    Use this when a player completes a game to see if they set a new record."""

    args_schema: Type[BaseModel] = CheckHighScoreInput
    hall_of_fame: HallOfFame = Field(default_factory=HallOfFame)

    def __init__(self, hall_of_fame: HallOfFame = None, **kwargs):
        if hall_of_fame is None:
            hall_of_fame = HallOfFame()
        super().__init__(hall_of_fame=hall_of_fame, **kwargs)
        logger.info("Hall of Fame tool initialized")

    def _run(self, input_data: str) -> str:
        """
        Check and record high score
        Returns a description of the result
        """
        logger.info(f"Received input data: {input_data}")

        try:
            import json

            # Parse the JSON input
            if isinstance(input_data, str):
                try:
                    data = json.loads(input_data.strip())
                except json.JSONDecodeError:
                    # Try to extract values manually if JSON parsing fails
                    import re
                    time_match = re.search(r'"?time_seconds"?\s*:\s*(\d+)', input_data)
                    diff_match = re.search(r'"?difficulty"?\s*:\s*"([^"]+)"', input_data)

                    if time_match and diff_match:
                        data = {
                            'time_seconds': int(time_match.group(1)),
                            'difficulty': diff_match.group(1),
                            'player_name': 'Player'
                        }
                    else:
                        return "Error: Could not parse input data. Expected JSON with time_seconds and difficulty."
            else:
                data = input_data

            # Extract values
            time_seconds = data.get('time_seconds')
            difficulty = data.get('difficulty')
            player_name = data.get('player_name', 'Player')

            if time_seconds is None or difficulty is None:
                return "Error: Missing required fields time_seconds or difficulty"

            # Ensure time_seconds is an integer
            time_seconds = int(time_seconds)

            logger.info(f"Checking high score: {time_seconds}s for '{difficulty}'")

            is_new_record, previous_record = self.hall_of_fame.check_and_record(
                time_seconds, difficulty, player_name
            )

            if is_new_record:
                if previous_record:
                    result = f"🏆 NEW HIGH SCORE! {time_seconds} seconds beats the previous record of {previous_record.time_seconds} seconds for {difficulty}. This is amazing!"
                else:
                    result = f"🎉 FIRST RECORD! {time_seconds} seconds is the first recorded time for {difficulty}. Congratulations!"

                logger.info(f"New record detected: {result}")
                return result
            else:
                result = f"Good time of {time_seconds} seconds for {difficulty}, but not a new record. Current best is {previous_record.time_seconds} seconds."
                logger.info(f"No new record: {result}")
                return result

        except Exception as e:
            error_msg = f"Error checking high score: {e}"
            logger.error(error_msg)
            return error_msg


class GetBestTimeTool(BaseTool):
    """
    Tool to get the best time for a difficulty level
    """

    name: str = "get_best_time"
    description: str = "Get the current best time for a specific difficulty level"
    args_schema: Type[BaseModel] = GetBestTimeInput
    hall_of_fame: HallOfFame = Field(default_factory=HallOfFame)

    def __init__(self, hall_of_fame: HallOfFame = None, **kwargs):
        if hall_of_fame is None:
            hall_of_fame = HallOfFame()
        super().__init__(hall_of_fame=hall_of_fame, **kwargs)

    def _run(self, difficulty: str) -> str:
        """Get best time for difficulty"""
        try:
            best_record = self.hall_of_fame.get_best_time(difficulty)

            if best_record:
                return f"Best time for {difficulty}: {best_record.time_seconds} seconds by {best_record.player_name} on {best_record.timestamp[:10]}"
            else:
                return f"No records found for {difficulty}"

        except Exception as e:
            return f"Error getting best time: {e}"


class GetAllRecordsTool(BaseTool):
    """
    Tool to get all hall of fame records
    """

    name: str = "get_all_records"
    description: str = "Get a summary of all hall of fame records across all difficulty levels"
    hall_of_fame: HallOfFame = Field(default_factory=HallOfFame)

    def __init__(self, hall_of_fame: HallOfFame = None, **kwargs):
        if hall_of_fame is None:
            hall_of_fame = HallOfFame()
        super().__init__(hall_of_fame=hall_of_fame, **kwargs)

    def _run(self, query: str = "") -> str:
        """Get all records summary"""
        try:
            return self.hall_of_fame.get_records_summary()
        except Exception as e:
            return f"Error getting records: {e}"


def create_hall_of_fame_tools(hall_of_fame: HallOfFame = None) -> list:
    """
    Create all hall of fame related tools
    Returns list of tools for the agent
    """
    hof = hall_of_fame or HallOfFame()

    return [
        HallOfFameTool(hof),
        GetBestTimeTool(hof),
        GetAllRecordsTool(hof)
    ]