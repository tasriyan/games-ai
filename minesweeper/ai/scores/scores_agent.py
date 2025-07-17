import logging

from langchain.agents import create_react_agent, AgentExecutor
from langchain_core.prompts import PromptTemplate

from minesweeper.ai.llm.base_provider import BaseProvider
from minesweeper.ai.scores.tools import HallOfFameTool
from minesweeper.ai.scores.tools_response import is_record_achieved
from minesweeper.game.game_scores_manager import GameScoresManager

logger = logging.getLogger(__name__)

def create_score_tools(scores_mgr: GameScoresManager) -> list:
    """
    Create all hall of fame related tools
    Returns list of tools for the agent
    """
    return [
        HallOfFameTool(hall_of_fame=scores_mgr)
    ]

class ScoresTrackingAgent:
    """
    ReAct agent that handles:
    - High score checking and recording
    - Hall of fame operations
    - Any future tool-based functionality
    """

    def __init__(self, llm_provider: BaseProvider, scores_mgr: GameScoresManager):
        self._llm_provider = llm_provider
        self._meta = {
            "temperature": 0.3,
            "max_tokens": 1000
        }

        # Setup tools
        self._scores_mgr = scores_mgr
        self.tools = create_score_tools(self._scores_mgr)

        # Setup ReAct agent
        self._setup_react_agent()

        logger.info("Tools Agent initialized")

    def _setup_react_agent(self):
        """Setup the ReAct agent with tools using the provider"""

        # Simple ReAct prompt focused on tool usage
        react_prompt = PromptTemplate.from_template("""
You are a tools specialist for a Minesweeper game. Your job is to use tools to check and record high scores.

You have access to the following tools:
{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Question: {input}
{agent_scratchpad}
""")

        # Create agent using the provider's LLM
        llm_instance = self._llm_provider.get_llm(self._meta)
        agent = create_react_agent(llm_instance, self.tools, react_prompt)

        # Create executor
        self.agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=10,
            max_execution_time=20,
            return_intermediate_steps=True
        )

        logger.info("ReAct agent setup complete")

    def check_high_score(self, time_seconds: int, difficulty: str, player_name: str = "Player") -> dict:
        """
        Check if time is a high score and return structured result
        Returns: {
            'is_new_record': bool,
            'message': str,
            'celebration_data': dict or None
        }
        """
        logger.info(f"Tools Agent checking high score: {time_seconds}s for {difficulty}")

        try:
            query = f"Check if {time_seconds} seconds is a new high score for difficulty '{difficulty}' for player '{player_name}'"

            result = self.agent_executor.invoke({"input": query})
            logger.info(f"TATYANA RECEIVED RESULT: {result}")
            response = result.get("output", "")
            logger.info(f"TATYANA RECEIVED RESULT OUTPUT: {result.get('output', '')}")

            is_new_record = is_record_achieved(result)
            if is_new_record:
                logger.info(f"TATYANA RECEIVED RESULT CONTAINING HIGH NEW SCORE OR FIRST RECORD")
            else:
                logger.info(f"TATYANA NEVER RECEIVED RESULT CONTAINING HIGH NEW SCORE OR FIRST RECORD")

            result_data = {
                'is_new_record': is_new_record,
                'message': response,
                'celebration_data': None
            }

            # If new record, create celebration data
            if is_new_record:
                result_data['celebration_data'] = self._create_celebration_data(time_seconds, difficulty)

            logger.info(f"High score check result: {result_data}")
            return result_data

        except Exception as e:
            logger.error(f"Error checking high score: {e}")
            return {
                'is_new_record': False,
                'message': f"Error checking high score: {e}",
                'celebration_data': None
            }

    def _create_celebration_data(self, time_seconds: int, difficulty: str) -> dict:
        """Create celebration popup data for new records"""
        return {
            "title": "🏆 New High Score!",
            "message": f"🎉 Amazing! You set a new record with {time_seconds} seconds on {difficulty}! 🎉",
            "bg_color": "#FFD700",
            "text_color": "#8B0000",
            "border_color": "#FF6347"
        }

    def get_best_time(self, difficulty: str) -> str:
        """Get best time for a difficulty"""
        try:
            query = f"What is the best time for difficulty '{difficulty}'?"
            result = self.agent_executor.invoke({"input": query})
            return result.get("output", "No record found")
        except Exception as e:
            logger.error(f"Error getting best time: {e}")
            return f"Error: {e}"

    def get_all_records(self) -> str:
        """Get all hall of fame records"""
        try:
            query = "Show me all the hall of fame records"
            result = self.agent_executor.invoke({"input": query})
            return result.get("output", "No records found")
        except Exception as e:
            logger.error(f"Error getting all records: {e}")
            return f"Error: {e}"
