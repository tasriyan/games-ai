import logging

import tkinter as tk

from minesweeper.ui.celebration_popup import CelebrationPopup
from minesweeper.ui.chat_panel import ChatPanel
from minesweeper.ui.companion_slider import CompanionSlider
from minesweeper.ui.game_board.board import Board
from minesweeper.ui.game_board.buttons import add_toolbar_buttons
from minesweeper.ui.game_settings.dialog import SettingsDialog
from minesweeper.ui.game_settings.settings_menu import SettingsMenu
from minesweeper.ui.progress_panel import ProgressPanel
from minesweeper.game.event_dispatcher import EventDispatcher
from minesweeper.game.game_config_manager import GameConfigManager
from minesweeper.game.llm_config_manager import LLMConfigManager

logger = logging.getLogger(__name__)

def initialize_ui(root: tk.Tk, dispatcher: EventDispatcher, game_mgr: GameConfigManager, llm_mgr: LLMConfigManager):
    logger.info("Creating UI components")

    # Create layout containers
    header_frame, info_frame, game_frame = _create_layout_containers(root)

    # Setup components in their containers
    _add_settings_menu(root, dispatcher, game_mgr, llm_mgr)
    _create_header(header_frame, dispatcher, game_mgr)
    _add_progress_panel(info_frame, dispatcher)
    add_toolbar_buttons(info_frame, dispatcher)
    _add_game_board(game_frame, dispatcher)
    _add_celebration_popup(root, dispatcher)
    _add_chat_panel(game_frame, dispatcher, game_mgr)

    logger.info("Game components initialized")

def _create_layout_containers(root):
    """Create the main layout structure"""
    # Main container
    main_container = tk.Frame(root, bg='#F5F5F5')
    main_container.pack(fill=tk.BOTH, expand=True)

    # Header frame
    header_frame = tk.Frame(main_container, height=50, width=450, bg='#FFFFFF')
    header_frame.pack(fill=tk.X, padx=15, pady=(10, 5))
    header_frame.pack_propagate(False)

    # Add separator
    separator1 = tk.Frame(main_container, height=1, bg='#E0E0E0')
    separator1.pack(fill=tk.X, padx=15)

    # Info bar frame
    info_frame = tk.Frame(main_container, height=60, bg='#FAFAFA')
    info_frame.pack(fill=tk.X, padx=15, pady=5)
    info_frame.pack_propagate(False)

    # Add separator
    separator2 = tk.Frame(main_container, height=1, bg='#E0E0E0')
    separator2.pack(fill=tk.X, padx=15)

    # Game area frame
    game_frame = tk.Frame(main_container, bg='#F5F5F5')
    game_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

    return header_frame, info_frame, game_frame

def _create_header(header_frame, dispatcher, game_mgr):
    """Create header with title and AI toggle"""
    # Game title
    title_label = tk.Label(
        header_frame,
        text="🎮 AI Minesweeper",
        font=('Segoe UI', 16, 'bold'),
        bg='#FFFFFF',
        fg='#2C3E50'
    )
    title_label.pack(side=tk.LEFT, pady=10)

    # AI toggle on the right
    _add_companion_slider(header_frame, dispatcher, game_mgr.get_ai_state() == "enabled")

def _add_settings_menu(root, dispatcher, game_mgr, llm_mgr):
    dlg = SettingsDialog(root, dispatcher, game_mgr, llm_mgr)
    return SettingsMenu(root, dispatcher, game_mgr, dlg)

def _add_progress_panel(root, dispatcher):
    return ProgressPanel(root, dispatcher)

def _add_game_board(root, dispatcher):
    return Board(root, dispatcher)

def _add_celebration_popup(root: tk.Tk, dispatcher):
    return CelebrationPopup(root, dispatcher)

def _add_chat_panel(root, dispatcher, game_mgr):
    return ChatPanel(root, dispatcher, game_mgr,  game_mgr.get_ai_state() == "enabled")

def _add_companion_slider(root, dispatcher, enabled):
    return CompanionSlider(root, dispatcher, enabled)