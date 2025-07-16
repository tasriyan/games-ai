import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from dataclasses import dataclass
from langchain_core.language_models import BaseLanguageModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage

logger = logging.getLogger(__name__)

@dataclass
class LLMMessage:
    """Message structure for LLM communication"""
    role: str  # "system", "user", "assistant"
    content: str


class BaseProvider(ABC):
    """Abstract base class for LLM providers"""

    @abstractmethod
    def get_llm(self, meta: Dict[str, Any]) -> BaseLanguageModel:
        """
        Get configured LLM instance with metadata parameters

        Args:
            meta: Dictionary containing model parameters like temperature, max_tokens, etc.

        Returns:
            BaseLanguageModel: Configured LangChain LLM instance
        """
        pass

    @abstractmethod
    def invoke(self, messages: List[LLMMessage], **kwargs) -> AIMessage:
        """
        Invoke the LLM with messages and return response

        Args:
            messages: List of LLMMessage objects
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            AIMessage: Response from the LLM
        """
        pass

    def _convert_messages(self, messages: List[LLMMessage]) -> List[BaseMessage]:
        """Convert LLMMessage objects to structured LangChain message format"""
        langchain_messages = []
        for msg in messages:
            if msg.role == "system":
                langchain_messages.append(SystemMessage(content=msg.content))
            elif msg.role == "user":
                langchain_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                langchain_messages.append(AIMessage(content=msg.content))
        return langchain_messages


class DefaultProvider(BaseProvider):
    def __init__(self):
        logger.info(f"Created DefaultProvider that serves as placeholder until AI settings are configured.")

    def get_llm(self, meta: Dict[str, Any]) -> BaseLanguageModel:
        return None

    def invoke(self, messages: List[LLMMessage], **kwargs) -> AIMessage:
        return None


