import logging
from typing import Dict, Any, List

from langchain_community.llms.ollama import Ollama
from langchain_core.language_models import BaseLanguageModel
from langchain_core.messages import AIMessage

from .base_provider import BaseProvider, LLMMessage

logger = logging.getLogger(__name__)

class OllamaSMLProvider(BaseProvider):
    """Ollama Small Language Model Provider implementation"""

    # 127.0.0.1, not "localhost": on Windows "localhost" is tried over IPv6 first, and every call
    # waits about two seconds for that to fail before it reaches Ollama.
    def __init__(self, base_url: str = "http://127.0.0.1:11434", model: str = "llama2"):
        self.base_url = base_url
        self.model = model
        self._llm_cache = {}
        logger.info(f"Initialized Ollama LLM Provider with model: {model} at {base_url}")

    def get_llm(self, meta: Dict[str, Any]) -> BaseLanguageModel:
        """Get Ollama LLM instance with specified parameters"""
        cache_key = f"{self.model}_{hash(frozenset(meta.items()))}"

        if cache_key not in self._llm_cache:
            logger.debug(f"Creating new Ollama LLM instance with params: {meta}")
            # Note: Ollama may not support all parameters that chat models do
            ollama_params = {
                "model": self.model,
                "base_url": self.base_url,
                "temperature": meta.get("temperature", 0.7),
            }

            # Add other supported parameters
            if "max_tokens" in meta:
                ollama_params["num_predict"] = meta["max_tokens"]

            self._llm_cache[cache_key] = Ollama(**ollama_params)
        else:
            logger.debug(f"Using cached Ollama LLM instance")

        return self._llm_cache[cache_key]

    def invoke(self, messages: List[LLMMessage], **kwargs) -> AIMessage:
        """Invoke Ollama LLM with messages"""
        logger.debug(f"Invoking Ollama LLM with {len(messages)} messages")
        try:
            llm = self.get_llm(kwargs)

            # For Ollama, we need to format messages as a single prompt
            # since it's typically a completion model, not a chat model
            prompt = self._convert_messages_to_prompt(messages)
            response = llm.invoke(prompt)

            # Wrap response in AIMessage for consistency
            logger.debug("Ollama LLM invocation successful")
            return AIMessage(content=response)
        except Exception as e:
            logger.error(f"Error invoking Ollama LLM: {e}")
            raise

    def _convert_messages_to_prompt(self, messages: List[LLMMessage]) -> str:
        """Convert messages to a single prompt for Ollama (completion model)"""
        logger.debug("Converting messages to prompt format for Ollama")
        prompt_parts = []
        for msg in messages:
            if msg.role == "system":
                prompt_parts.append(f"System: {msg.content}")
            elif msg.role == "user":
                prompt_parts.append(f"Human: {msg.content}")
            elif msg.role == "assistant":
                prompt_parts.append(f"Assistant: {msg.content}")

        return "\n\n".join(prompt_parts) + "\n\nAssistant:"