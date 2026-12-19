import logging
import re

from minesweeper.ai.companion.house_lines import describe_moment
from minesweeper.ai.companion.reply_cleanup import MOODS, strip_thinking
from minesweeper.ai.llm.base_provider import BaseProvider, LLMMessage
from minesweeper.game.game_config_manager import GameConfigManager

logger = logging.getLogger(__name__)

CONTEXT_SIZE = 20

class CreativeAgent:
    """
    Creative agent that handles:
    - Mood detection from user messages
    - Color theme generation based on mood
    - Natural conversation and emotional support
    """

    def __init__(self, llm_provider: BaseProvider, game_mgr: GameConfigManager, style: str = "classic"):
        self._game_mgr = game_mgr
        self._llm_provider = llm_provider
        self._meta = {
            "temperature": 0.8,
            "max_tokens": 2000
        }

        # "hotel" is the web screen: short prompts built on the spot, a mood word instead of a colour scheme,
        # and one-line remarks about the game. "classic" is the Tk window and behaves as it always has.
        self._style = style
        self._hotel_chat_meta = {"temperature": 0.8, "max_tokens": 160}
        self._remark_meta = {"temperature": 0.9, "max_tokens": 60}
        self._mood_meta = {"temperature": 0.0, "max_tokens": 4}
        self.last_error = ""
        self.detected_mood = ""  # the mood read from the latest chat message, "" when it showed none

        # Conversation state
        self.conversation_history = []
        self.current_mood = 'neutral'

        logger.info("Creative Agent initialized")

    def process_user_message(self, message: str, game_context: str = "") -> str:
        """
        Process user message and generate response with potential theme change
        Returns: AI response (may contain THEME_CHANGE: JSON)
        """
        logger.info(f"Creative Agent processing: '{message}'")

        try:
            # Add to conversation history
            self.conversation_history.append({"role": "user", "content": message})
            logger.info(f"Current conversation history: {self.conversation_history}")

            # Get creative system prompt and the conversation context
            if self._style == "hotel":
                system_prompt = self._game_mgr.get_hotel_chat_prompt()
                meta = self._hotel_chat_meta
                self.detected_mood = self._read_mood(message)
                if self.detected_mood:
                    self.current_mood = self.detected_mood
                context = self._build_hotel_context(message, game_context)
            else:
                context = self._build_context(message)
                system_prompt = self._game_mgr.get_system_prompt()
                meta = self._meta

            # Create messages for LLM using the provider
            messages = [
                LLMMessage(role="system", content=system_prompt),
                LLMMessage(role="user", content=context)
            ]

            response = self._llm_provider.invoke(messages, **meta)
            ai_response = response.content.strip()
            self.last_error = ""

            logger.info(f"Creative Agent response: '{ai_response}'")

            # Add to conversation history
            self.conversation_history.append({"role": "assistant", "content": ai_response})

            return ai_response

        except Exception as e:
            logger.error(f"Error in creative agent: {e}")
            self.last_error = str(e)
            if self._style == "hotel":
                return ""  # the hotel screen says what went wrong in its own words
            return "I'm having trouble thinking creatively right now. How are you feeling? 😊"

    def _read_mood(self, message: str) -> str:
        """One tiny question to the model: how does the writer of this message feel? Returns "" for no clear mood."""
        try:
            messages = [
                LLMMessage(role="system", content=self._game_mgr.persona_generator.get_mood_check_prompt()),
                LLMMessage(role="user", content=f'Message: "{message}"\nFeeling:')
            ]
            answer = strip_thinking(self._llm_provider.invoke(messages, **self._mood_meta).content).lower()
            words = re.findall(r"[a-z]+", answer)
            mood = words[0] if words else ""
            return mood if mood in MOODS else ""
        except Exception as e:
            logger.warning(f"Could not read the mood: {e}")
            return ""

    def process_game_moment(self, moment: dict) -> str:
        """
        One short remark about something that just happened on the board.
        moment: {"beat": name of the moment, "facts": numbers about it, "game": one line about the game so far}
        Returns the remark, or "" when the model could not be reached.
        """
        beat = moment.get("beat", "")
        logger.info(f"Creative Agent remarking on: {beat}")

        try:
            player = self._game_mgr.get_player()[0]
            happened = describe_moment(beat, moment.get("facts", {}), player)
            if not happened:
                return ""

            message = f"What just happened: {happened}"
            if moment.get("game"):
                message += f"\nThe game so far: {moment['game']}"
            message += f"\nYour one remark to {player or 'the player'}:"

            messages = [
                LLMMessage(role="system", content=self._game_mgr.get_hotel_remark_prompt()),
                LLMMessage(role="user", content=message)
            ]
            response = self._llm_provider.invoke(messages, **self._remark_meta)
            self.last_error = ""
            return response.content.strip()

        except Exception as e:
            logger.error(f"Error remarking on {beat}: {e}")
            self.last_error = str(e)
            return ""

    def _build_hotel_context(self, message: str, game_context: str) -> str:
        """What the model sees for a chat message on the hotel screen: the facts, the talk so far, then the message."""
        player = self._game_mgr.get_player()[0] or "The player"
        parts = []
        if game_context:
            parts.append("Facts about the game. Use them only if the player asks about them, "
                         f"and then quote the numbers exactly:\n{game_context}")

        earlier = self.conversation_history[:-1][-CONTEXT_SIZE:]
        if earlier:
            lines = [f"{player if msg['role'] == 'user' else 'You'}: {msg['content']}" for msg in earlier]
            parts.append("The conversation so far:\n" + "\n".join(lines))

        if self.detected_mood:
            sky = self._game_mgr.persona_generator.SKY_WORDS[self.detected_mood]
            parts.append(f"{player} seems {self.detected_mood}, so the hotel has just changed its sky to {sky} "
                         "to suit them. You may mention the new sky.")

        parts.append(f'{player} says: "{message}"\nYour reply:')
        context = "\n\n".join(parts)
        logger.info(f"Creative Agent context: '{context}'")
        return context

    def _build_context(self, message: str) -> str:
        context = f"Current user message: {message}\n\n"

        if self.conversation_history:
            context += "Recent conversation:\n"
            # Include last N messages for context
            recent = self.conversation_history[-CONTEXT_SIZE:]
            for msg in recent:
                role = "User" if msg["role"] == "user" else "AI"
                context += f"{role}: {msg['content']}\n"

        context += f"\nCurrent mood: {self.current_mood}"
        logger.info(f"Creative Agent context: '{context}'")
        return context

    def process_game_won(self, time_seconds: int, difficulty: str) -> str:
        """
        Generate congratulatory message for game completion
        (No high score checking - that's for the tools agent)
        """
        logger.info(f"Creative Agent processing game won: {time_seconds}s on {difficulty}")

        try:
            system_prompt = self._game_mgr.get_celebration_prompt()

            message = f"The player just won a game in {time_seconds} seconds on {difficulty} difficulty! Generate an enthusiastic congratulatory message. Keep it short and sweet since the tools agent will handle high score checking."

            messages = [
                LLMMessage(role="system", content=system_prompt),
                LLMMessage(role="user", content=message)
            ]
            response = self._llm_provider.invoke(messages, **self._meta)

            return response.content.strip()

        except Exception as e:
            logger.error(f"Error in game won processing: {e}")
            return "🎉 Great job! That was awesome! 🎉"