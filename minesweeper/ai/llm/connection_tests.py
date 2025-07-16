import logging
from ai.llm.base_provider import LLMMessage
from ai.llm.provider_factory import create_llm_provider_safe

logger = logging.getLogger(__name__)

def test_api_connection_with_provider(provider: str, model: str, api_key: str, **kwargs) -> bool:
    """Test API connection by creating a provider instance and testing it"""
    try:

        logger.info(f"Testing API connection using provider factory for {provider}")

        # Create provider instance
        provider_instance = create_llm_provider_safe(provider, api_key, model, **kwargs)

        if provider_instance is None:
            logger.error(f"Failed to create provider instance for {provider}")
            return False

        # Test with a minimal request
        test_messages = [LLMMessage(role="user", content="Hi")]
        response = provider_instance.invoke(test_messages, temperature=0.1, max_tokens=10)

        if response and response.content:
            logger.info(f"API connection test successful for {provider}")
            return True
        else:
            logger.error(f"No response received from {provider}")
            return False

    except Exception as e:
        logger.error(f"API connection test failed for {provider}: {e}")
        return False