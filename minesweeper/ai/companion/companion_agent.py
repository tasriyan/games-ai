import logging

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

    def __init__(self, llm_provider: BaseProvider, game_mgr: GameConfigManager):
        self._game_mgr = game_mgr
        self._llm_provider = llm_provider
        self._meta = {
            "temperature": 0.8,
            "max_tokens": 2000
        }

        # Conversation state
        self.conversation_history = []
        self.current_mood = 'neutral'

        logger.info("Creative Agent initialized")

    def process_user_message(self, message: str) -> str:
        """
        Process user message and generate response with potential theme change
        Returns: AI response (may contain THEME_CHANGE: JSON)
        """
        logger.info(f"Creative Agent processing: '{message}'")

        try:
            # Add to conversation history
            self.conversation_history.append({"role": "user", "content": message})
            logger.info(f"Current conversation history: {self.conversation_history}")

            # Create conversation context
            context = self._build_context(message)

            # Get creative system prompt
            system_prompt = self._game_mgr.get_system_prompt()

            # Create messages for LLM using the provider
            messages = [
                LLMMessage(role="system", content=system_prompt),
                LLMMessage(role="user", content=context)
            ]

            response = self._llm_provider.invoke(messages, **self._meta)
            ai_response = response.content.strip()

            logger.info(f"Creative Agent response: '{ai_response}'")

            # Add to conversation history
            self.conversation_history.append({"role": "assistant", "content": ai_response})

            return ai_response

        except Exception as e:
            logger.error(f"Error in creative agent: {e}")
            return "I'm having trouble thinking creatively right now. How are you feeling? 😊"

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