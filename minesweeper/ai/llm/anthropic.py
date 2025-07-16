import logging
from typing import List, Dict, Any

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseLanguageModel
from langchain_core.messages import AIMessage

from ai.llm.base_provider import BaseProvider, LLMMessage

logger = logging.getLogger(__name__)


class AnthropicLLMProvider(BaseProvider):
    """Anthropic LLM Provider implementation"""

    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        self.api_key = api_key
        self.model = model
        self._llm_cache = {}
        logger.info(f"Initialized Anthropic LLM Provider with model: {model}")

    def get_llm(self, meta: Dict[str, Any]) -> BaseLanguageModel:
        """Get Anthropic Claude instance with specified parameters"""
        cache_key = f"{self.model}_{hash(frozenset(meta.items()))}"

        if cache_key not in self._llm_cache:
            logger.debug(f"Creating new Anthropic LLM instance with params: {meta}")
            self._llm_cache[cache_key] = ChatAnthropic(
                api_key=self.api_key,
                model=self.model,
                temperature=meta.get("temperature", 0.7),
                max_tokens=meta.get("max_tokens", 1000),
                **{k: v for k, v in meta.items() if k not in ["temperature", "max_tokens"]}
            )
        else:
            logger.debug(f"Using cached Anthropic LLM instance")

        return self._llm_cache[cache_key]

    def invoke(self, messages: List[LLMMessage], **kwargs) -> AIMessage:
        """Invoke Anthropic LLM with messages"""
        logger.debug(f"Invoking Anthropic LLM with {len(messages)} messages")
        try:
            llm = self.get_llm(kwargs)
            langchain_messages = self._convert_messages(messages)
            response = llm.invoke(langchain_messages)
            logger.debug("Anthropic LLM invocation successful")
            return response
        except Exception as e:
            logger.error(f"Error invoking Anthropic LLM: {e}")
            raise