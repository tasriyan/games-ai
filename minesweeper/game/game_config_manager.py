import json
import os
import logging
from pathlib import Path
from typing import Dict

from minesweeper.game.persona_generator import PersonaGenerator

logger = logging.getLogger(__name__)


class GameConfigManager:
    """Manages AI configuration including settings persistence and prompt generation"""

    def __init__(self, config_file: str):
        self.config_file = config_file
        self.persona_generator = PersonaGenerator()

        # Current runtime configuration
        self._current_config = {
            'player': {
                'name': '',
                'description': ''
            },
            'ai': {
                'enabled': False,
                'provider': '',
                'api_key': '---------',
                'model': '',
                'persona': 'Your friend',
                'custom_persona': '',
                'system_prompt': '',
                'greeting_message': '',
                'celebration_prompt': ''
            }
        }

        # Load existing config if available
        self._load()

    def save(self,
             player_name: str,
             player_description: str,
             ai_enabled: bool,
             llm_provider: str,
             api_key: str,
             model: str,
             persona_data) -> bool:
        """Save AI configuration to file and update runtime config"""
        try:
            # Determine the actual persona description
            persona = persona_data["persona"]
            persona_description = persona_data["persona_description"]
            system_prompt, greeting_message = self.persona_generator.generate_persona_prompts(persona_data)
            celebration_prompt = self.persona_generator.get_celebration_prompt(persona, persona_description)
            # Create config dictionary
            config = {
                'player': {
                    'name': player_name,
                    'description': player_description,
                },
                'ai': {
                    'enabled': ai_enabled,
                    'provider': llm_provider,
                    'api_key': api_key,
                    'model': model,
                    'persona': persona,
                    'custom_persona': persona_description,
                    'system_prompt': system_prompt,
                    'greeting_message': greeting_message,
                    'celebration_prompt': celebration_prompt,
                    'version': '1.0'
                }
            }

            # Save to file
            Path(self.config_file).parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)

            # Update runtime config
            self._current_config.update(config)

            logger.info(f"AI config saved successfully: model={model}, persona={persona}")
            return True

        except Exception as e:
            logger.error(f"Error saving AI config: {e}")
            return False

    def _load(self) -> Dict:
        try:
            if self.config_file and os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)

                # Update runtime config
                self._current_config.update(config)

                logger.info(f"AI config loaded successfully: model={config.get('model')}, persona={config.get('persona')}")
                return config
            else:
                logger.info("No AI config file found, using defaults")
                return self._current_config

        except Exception as e:
            logger.error(f"Error loading AI config: {e}")
            return self._current_config

    def get_llm_provider(self):
        return self._current_config.get('ai', {}).get('provider', '')

    def get_api_key(self) -> str:
        return self._current_config.get('ai', {}).get('api_key', '--------')

    def get_model(self) -> str:
        return self._current_config.get('ai', {}).get('model', '')

    def get_persona(self) -> str:
        return self._current_config.get('ai', {}).get('persona', 'General friendly AI')

    def get_player(self) -> tuple:
        config = self._current_config.get('player', {})
        name = config.get("name", "")
        descr = config.get("description", "")

        return name, descr

    def get_custom_persona(self) -> str:
        return self._current_config.get('ai', {}).get('custom_persona', '')

    def get_ai_state(self) -> str:
        ai_enabled = self._current_config.get('ai', {}).get('enabled', False)
        if ai_enabled:
            return "enabled"
        else:
            return "disabled"

    def get_system_prompt(self) -> str:
        prompt = self._current_config.get('ai', {}).get('system_prompt', '')
        if not prompt:
            # Generate default prompt if not available
            prompt, _ = self.persona_generator.generate_persona_prompts({ "persona_name": 'General friendly AI'})
            self._current_config['ai']['system_prompt'] = prompt
        return prompt

    def get_greeting_message(self) -> str:
        try:
            greeting = self._current_config.get('ai', {}).get('greeting_message', '')
            if not greeting:
                # Generate default greeting if not available
                _, greeting = self.persona_generator.generate_persona_prompts({ "persona_name": 'General friendly AI'})
                self._current_config['ai']['greeting_message'] = greeting
        except:
            greeting = "I'm sorry, but your AI is not configured. Please go to settings menu to configure your AI."
        return greeting

    def get_celebration_prompt(self) -> str:
        prompt = self._current_config.get('ai', {}).get('celebration_prompt', '')
        if not prompt:
            # Generate default prompt if not available
            prompt = self.persona_generator.get_celebration_prompt('General friendly AI')
            self._current_config['ai']['celebration_prompt'] = prompt
        return prompt

    # ---- Hotel screen ----

    def is_ai_enabled(self) -> bool:
        return bool(self._current_config.get('ai', {}).get('enabled', False))

    def set_ai_enabled(self, enabled: bool) -> bool:
        """Remember the companion on/off switch between sessions. Everything else in the file is kept."""
        try:
            self._current_config.setdefault('ai', {})['enabled'] = bool(enabled)
            Path(self.config_file).parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._current_config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            logger.error(f"Error saving AI on/off state: {e}")
            return False

    def get_hotel_remark_prompt(self) -> str:
        return self.persona_generator.get_hotel_remark_prompt(
            self.get_persona(), self.get_custom_persona(), self.get_player()[0])

    def get_hotel_chat_prompt(self) -> str:
        name, description = self.get_player()
        return self.persona_generator.get_hotel_chat_prompt(
            self.get_persona(), self.get_custom_persona(), name, description)

    def has_valid_config(self) -> bool:
        api_key = self.get_api_key()
        model = self.get_model()
        disabled = self.get_ai_state() == 'disabled'
        return bool((api_key and model) or disabled)

    def get_config_summary(self) -> str:
        api_key = self.get_api_key()
        if len(api_key):
            masked_key = f"{api_key[:8]}...{api_key[-4:]}" if len(api_key) > 12 else "Not set"
        else:
            masked_key = "Not set"
        return f"""
Player: {self.get_player()[0]}


AI Configuration:

Currently: {self.get_ai_state()}
Provider: {self.get_llm_provider()}
Model: {self.get_model()}
API Key: {masked_key}
Persona: {self.get_persona()}
Prompts Generated: {'Yes' if self.get_system_prompt() else 'No'}"""