import logging
from typing import List, Any, Dict

from langchain_core.language_models import BaseLanguageModel
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from ai.llm.base_provider import BaseProvider, LLMMessage

logger = logging.getLogger(__name__)


class OpenAILLMProvider(BaseProvider):
    """OpenAI LLM Provider implementation"""

    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        self._llm_cache = {}
        logger.info(f"Initialized OpenAI LLM Provider with model: {model}")

    def get_llm(self, meta: Dict[str, Any]) -> BaseLanguageModel:
        """Get OpenAI ChatGPT instance with specified parameters"""
        # Create cache key from meta parameters
        cache_key = f"{self.model}_{hash(frozenset(meta.items()))}"

        if cache_key not in self._llm_cache:
            logger.debug(f"Creating new OpenAI LLM instance with params: {meta}")
            self._llm_cache[cache_key] = ChatOpenAI(
                api_key=self.api_key,
                model=self.model,
                temperature=meta.get("temperature", 0.7),
                max_tokens=meta.get("max_tokens", 1000),
                **{k: v for k, v in meta.items() if k not in ["temperature", "max_tokens"]}
            )
        else:
            logger.debug(f"Using cached OpenAI LLM instance")

        return self._llm_cache[cache_key]

    def invoke(self, messages: List[LLMMessage], **kwargs) -> AIMessage:
        """Invoke OpenAI LLM with messages"""
        logger.debug(f"Invoking OpenAI LLM with {len(messages)} messages")
        try:
            llm = self.get_llm(kwargs)
            langchain_messages = self._convert_messages(messages)
            response = llm.invoke(langchain_messages)
            logger.debug("OpenAI LLM invocation successful")
            return response
        except Exception as e:
            logger.error(f"Error invoking OpenAI LLM: {e}")
            raise