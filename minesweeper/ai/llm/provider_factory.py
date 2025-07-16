import logging
from typing import Optional

from ai.llm.anthropic import AnthropicLLMProvider
from ai.llm.base_provider import BaseProvider, DefaultProvider
from ai.llm.ollama import OllamaSMLProvider
from ai.llm.openai import OpenAILLMProvider

logger = logging.getLogger(__name__)

def create_llm_provider(provider: str, api_key: str, model: str, **kwargs) -> BaseProvider:
    """
    Factory method to create LLM providers based on provider name
    """
    logger.info(f"Creating LLM provider: {provider} with model: {model}")

    try:
        provider_lower = provider.lower()

        if provider_lower == "openai":
            logger.debug("Creating OpenAI provider")
            return OpenAILLMProvider(api_key=api_key, model=model)

        elif provider_lower == "anthropic":
            logger.debug("Creating Anthropic provider")
            return AnthropicLLMProvider(api_key=api_key, model=model)

        elif provider_lower == "ollama":
            logger.debug("Creating Ollama provider")
            # Ollama-specific parameters
            base_url = kwargs.get("base_url", "http://localhost:11434")
            return OllamaSMLProvider(base_url=base_url, model=model)

        else:
            error_msg = f"Unsupported provider: {provider}. Supported providers: OpenAI, Anthropic, Ollama"
            logger.error(error_msg)
            raise ValueError(error_msg)

    except Exception as e:
        logger.error(f"Failed to create provider {provider}: {e}")
        raise

def create_llm_provider_safe(provider: str, api_key: str, model: str, **kwargs) -> Optional[BaseProvider]:
    """Safe factory method that returns None instead of raising exceptions"""
    try:
        return create_llm_provider(provider, api_key, model, **kwargs)
    except Exception as e:
        logger.error(f"Safe provider creation failed for {provider}: {e}")
        return DefaultProvider()