import json
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path

logger = logging.getLogger(__name__)

class LLMConfigManager:
    """
    Read-only configuration manager for LLM providers and models
    """

    def __init__(self, config_file_path: str):
        self.config_file_path = Path(config_file_path)
        self._config_data = None
        self._load()

        logger.info(f"LLM Config Manager initialized with {len(self.get_provider_names())} providers")

    def _load(self) -> None:
        """Load configuration from JSON file"""
        try:
            if not self.config_file_path.exists():
                logger.error(f"Configuration file not found: {self.config_file_path}")
                raise FileNotFoundError(f"Configuration file not found: {self.config_file_path}")

            with open(self.config_file_path, 'r', encoding='utf-8') as file:
                self._config_data = json.load(file)

            logger.info(f"Successfully loaded configuration from {self.config_file_path}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise ValueError(f"Invalid JSON in configuration file: {e}")
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise

    def get_provider_names(self) -> List[str]:
        if not self._config_data:
            logger.warning("No configuration data available")
            return []

        provider_names = [provider["name"] for provider in self._config_data["providers"]]
        logger.debug(f"Available provider names: {provider_names}")
        return provider_names

    def get_provider_by_name(self, provider_name: str) -> Optional[Dict[str, Any]]:
        if not self._config_data:
            logger.warning("No configuration data available")
            return None

        for provider in self._config_data["providers"]:
            if provider["name"] == provider_name:
                logger.debug(f"Retrieved info for provider '{provider_name}': {provider}")
                return provider.copy()

        logger.warning(f"Provider '{provider_name}' not found")
        return None

    def get_models_for_provider(self, provider_name: str) -> List[str]:
        provider = self.get_provider_by_name(provider_name)
        if not provider:
            logger.warning(f"No models found for provider '{provider_name}'")
            return []

        models = provider.get("models", [])
        logger.debug(f"Available models for '{provider_name}': {models}")
        return models