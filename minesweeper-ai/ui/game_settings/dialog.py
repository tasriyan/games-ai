import tkinter as tk
from tkinter import messagebox
import logging

from ai.llm.connection_tests import test_api_connection_with_provider
from business_logic.game_config_manager import get_game_config_manager
from business_logic.event_dispatcher import (
    EventDispatcher,
    Events)
from business_logic.llm_config_manager import get_llm_config_manager
from ui.game_settings.ai_model import AIModel
from ui.game_settings.ai_apikey import AIApiKey
from ui.game_settings.ai_persona import AIPersona
from ui.game_settings.player import Player
from ui.game_settings.buttons import (
    TestConnectionButtonWidget,
    SaveButtonWidget,
    CancelButtonWidget)
from ui.game_settings.dialog_layout import (
    create_main_frame,
    create_player_frame,
    create_ai_frame,
    create_main_title,
    create_ai_config_frame,
    create_button_frame)

logger = logging.getLogger(__name__)


class SettingsDialog:
    """
    Dialog for configuring AI settings with LLM provider support
    """

    def __init__(self, parent: tk.Tk, dispatcher: EventDispatcher):
        self.parent = parent
        self._dispatcher = dispatcher
        self._game_config_manager = get_game_config_manager()
        self._llm_config_manager = get_llm_config_manager()
        self._dialog = None

        # Available personas
        self.personas = [
            "General friendly AI",
            "Oscar Wilde",
            "Sherlock Holmes",
            "Captain Jack Sparrow",
            "Einstein",
            "Shakespeare",
            "Robin Williams",
            "Custom..."
        ]

    def show_dialog(self):
        logger.info("Showing game settings dialog")

        self._dialog = tk.Toplevel(self.parent)
        self._dialog.title("Game Settings")
        self._dialog.geometry("550x850")
        self._dialog.resizable(False, True)
        self._dialog.configure(bg='#F8F9FA')

        # Make it modal
        self._dialog.transient(self.parent)
        self._dialog.grab_set()

        # Center the dialog
        self._center_dialog()

        # Create the UI
        self._add_widgets()

        # Load current settings
        self._load_current_settings()
        logger.info("Game settings dialog displayed successfully")

    def _center_dialog(self):
        logger.debug("Centering game settings dialog")
        self._dialog.update_idletasks()

        parent_x = self.parent.winfo_x()
        parent_y = self.parent.winfo_y()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()

        dialog_width = self._dialog.winfo_width()
        dialog_height = self._dialog.winfo_height()

        x = parent_x + (parent_width - dialog_width) // 2
        y = parent_y + (parent_height - dialog_height) // 2

        self._dialog.geometry(f"+{x}+{y}")
        logger.debug(f"Dialog centered at position ({x}, {y})")

    def _add_widgets(self):
        main_frame = create_main_frame(self._dialog)
        create_main_title(main_frame)

        player_frame = create_player_frame(main_frame)
        self.player_widget = Player(player_frame)
        self.player_widget.add()

        ai_frame = create_ai_frame(main_frame)
        ai_config_frame = create_ai_config_frame(ai_frame)

        # Pass the LLM config manager to AIModel widget
        self.ai_model_widget = AIModel(ai_config_frame)
        self.ai_model_widget.add()

        self.api_key_widget = AIApiKey(ai_config_frame)
        self.api_key_widget.add()

        # In dialog.py:
        self.ai_persona_widget = AIPersona(ai_config_frame, dialog=self._dialog)
        self.ai_persona_widget.add(self.personas)

        self.test_connection_widget = TestConnectionButtonWidget(ai_config_frame)
        self.test_connection_widget.add(self._on_test_connection)

        button_frame = create_button_frame(main_frame)
        self.save_button_widget = SaveButtonWidget(button_frame)
        self.save_button_widget.add(self._on_save)

        self.cancel_button_widget = CancelButtonWidget(button_frame)
        self.cancel_button_widget.add(self._on_cancel)

    def _load_current_settings(self):
        try:
            # Set player
            player_name, player_descr = self._game_config_manager.get_player()
            self.player_widget.load(player_name, player_descr)

            # Set provider and model
            provider = self._game_config_manager.get_llm_provider()
            model = self._game_config_manager.get_model()
            self.ai_model_widget.load(provider, model)

            # Set API key
            api_key = self._game_config_manager.get_api_key()
            self.api_key_widget.load(api_key)

            # Set persona
            persona = self._game_config_manager.get_persona()
            custom_persona = self._game_config_manager.get_custom_persona()
            self.ai_persona_widget.load(self.personas, persona, custom_persona)

            logger.info("Current settings loaded successfully")

        except Exception as e:
            logger.error(f"Error loading current settings: {e}")

    def _on_test_connection(self):
        """Test the API connection"""
        logger.info("Starting API connection test")
        try:
            api_key = self.api_key_widget.get_key()
            provider_name = self.ai_model_widget.get_provider()
            model = self.ai_model_widget.get_model()

            if not api_key:
                logger.warning("API connection test failed: No API key provided")
                messagebox.showwarning("Missing API Key", "Please enter an API key to test.")
                return

            if not provider_name:
                logger.warning("API connection test failed: No provider selected")
                messagebox.showwarning("Missing Provider", "Please select a provider to test.")
                return

            if not model:
                logger.warning("API connection test failed: No model selected")
                messagebox.showwarning("Missing Model", "Please select a model to test.")
                return

            logger.debug(f"Testing API connection with provider: {provider_name}, model: {model}")
            # Test the connection
            success = test_api_connection_with_provider(provider=provider_name, model=model, api_key=api_key)

            if success:
                logger.info("API connection test successful")
                messagebox.showinfo("Connection Test", "✅ API connection successful!")
            else:
                logger.warning("API connection test failed")
                messagebox.showerror("Connection Test",
                                     "❌ API connection failed. Please check your API key, provider, and model.")

        except Exception as e:
            logger.error(f"Error testing connection: {e}")
            messagebox.showerror("Connection Test", f"Error testing connection: {e}")

    def _on_save(self):
        logger.info("Attempting to save AI settings")
        try:

            api_key = self.api_key_widget.get_key()
            provider_name = self.ai_model_widget.get_provider()
            model = self.ai_model_widget.get_model()
            persona = self.ai_persona_widget.get_persona()
            player_name, player_descr = self.player_widget.get_player()

            # Validate required fields
            if not provider_name:
                logger.warning("Save failed: No provider selected")
                messagebox.showwarning("Missing Provider", "Please select a provider.")
                return

            if not model:
                logger.warning("Save failed: No model selected")
                messagebox.showwarning("Missing Model", "Please select a model.")
                return

            # Handle custom persona
            custom_persona_description = ""
            if persona == "Custom...":
                custom_persona_description = self.ai_persona_widget.get_custom_persona()
                if not custom_persona_description:
                    logger.warning("Save failed: Missing custom persona description")
                    messagebox.showwarning("Missing Custom Persona", "Please enter a custom persona description.")
                    return
                persona = custom_persona_description.splitlines()[0].strip('\n')

            persona_data = {
                "player_name": player_name,
                "player_description": player_descr,
                "persona_description": custom_persona_description,
                "persona": persona
            }

            logger.info("Saving configuration")
            # Save the configuration
            success = self._game_config_manager.save_config(
                player_name=player_name,
                player_description=player_descr,
                ai_enabled=True,
                api_key=api_key,
                llm_provider=provider_name,
                model=model,
                persona_data=persona_data
            )

            if success:
                logger.info("AI settings saved successfully")
                self._dispatcher.publish(Events.NEW_AI_CONFIG, data={
                    "api_key": api_key,
                    "provider_name": provider_name,
                    "model": model,
                    "persona": persona
                })
                messagebox.showinfo("Settings Saved",
                                    "✅ AI settings saved successfully!\n\nThe new settings will be applied immediately.")
                self._dialog.destroy()
            else:
                logger.error("Failed to save AI settings")
                messagebox.showerror("Save Error", "❌ Failed to save settings. Please try again.")

        except Exception as e:
            logger.error(f"Error saving settings: {e}")
            messagebox.showerror("Save Error", f"Error saving settings: {e}")

    def _on_cancel(self):
        logger.info("AI settings dialog cancelled")
        self._dialog.destroy()


def open_game_settings_dialog(parent: tk.Tk, dispatcher: EventDispatcher):
    dialog = SettingsDialog(parent, dispatcher)
    dialog.show_dialog()