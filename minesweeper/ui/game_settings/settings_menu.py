import tkinter as tk
from tkinter import messagebox
import logging

from business_logic.event_dispatcher import EventDispatcher
from ui.game_settings.dialog import open_game_settings_dialog
from business_logic.game_config_manager import get_game_config_manager

logger = logging.getLogger(__name__)


class SettingsMenu:
    """
    Manages the settings menu and its options
    """

    def __init__(self, root: tk.Tk, dispatcher: EventDispatcher):
        self.root = root
        self._dispatcher = dispatcher
        self._game_config_manager = get_game_config_manager()
        logger.info("Initializing settings menu")
        self._create_ui()

    def _create_ui(self):
        logger.debug("Creating settings menu")
        # Get or create the menu bar
        if not hasattr(self.root, 'menubar') or self.root.menubar is None:
            self.root.menubar = tk.Menu(self.root, font=('Segoe UI', 11))
            self.root.config(menu=self.root.menubar)
            logger.debug("Created new menu bar")

        # Create Settings menu
        self.settings_menu = tk.Menu(self.root.menubar, tearoff=0, font=('Segoe UI', 11))
        self.root.menubar.add_cascade(label="⚙️ Settings", menu=self.settings_menu, font=('Segoe UI', 11))

        # Add Game settings option with icon
        self.settings_menu.add_command(
            label="🎮 Game Settings...",
            command=self.open_game_settings,
            accelerator="Ctrl+Shift+A"
        )

        self.settings_menu.add_separator()

        # Add other settings options with icons
        self.settings_menu.add_command(
            label="🎯 Board Settings...",
            command=self._show_board_settings,
            state="disabled"  # Placeholder for future
        )

        self.settings_menu.add_separator()

        # Add info/about with icon
        self.settings_menu.add_command(
            label="ℹ️ About Game Config...",
            command=self._show_game_info
        )

        # Bind keyboard shortcut
        self.root.bind("<Control-Shift-A>", lambda e: self.open_game_settings())

        logger.info("Settings menu created successfully")

    def open_game_settings(self):
        logger.info("Opening game settings dialog")

        try:
            open_game_settings_dialog(self.root, dispatcher=self._dispatcher)

        except Exception as e:
            logger.error(f"Error opening game settings: {e}")
            messagebox.showerror("Error", f"Failed to open game settings: {e}")

    def _show_board_settings(self):
        logger.info("Game board settings requested (placeholder)")
        messagebox.showinfo("Coming Soon", "Game board settings will be available in a future update!")

    def _show_game_info(self):
        """Show current AI configuration info"""
        logger.info("Showing player and AI configuration info")
        try:
            config_summary = self._game_config_manager.get_config_summary()

            messagebox.showinfo("Game Configuration", config_summary)
            logger.debug("Game configuration info displayed successfully")

        except Exception as e:
            logger.error(f"Error showing game info: {e}")
            messagebox.showerror("Error", f"Failed to get game info: {e}")

    def update_menu_state(self):
        """Update menu state based on current configuration"""
        logger.debug("Updating menu state")
        try:
            has_valid_config = self._game_config_manager.has_valid_config()

            # Could enable/disable menu items based on config state
            # For now, all items remain enabled
            logger.debug(f"Menu state updated - valid config: {has_valid_config}")

        except Exception as e:
            logger.error(f"Error updating menu state: {e}")


def add_settings_menu(root: tk.Tk, dispatcher: EventDispatcher) -> SettingsMenu:
    return SettingsMenu(root, dispatcher)