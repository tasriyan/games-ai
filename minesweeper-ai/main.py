import logging
import os
import sys
import tkinter as tk
from tkinter import messagebox

from ai.multi_agents_coordinator import create_multi_agent_coordinator
from business_logic.game_config_manager import get_game_config_manager

from business_logic.event_dispatcher import EventDispatcher
from business_logic.game import MinesweeperGame

from ui.chat_panel import add_chat_panel
from ui.game_board.board import add_game_board
from ui.game_board.buttons import add_toolbar_buttons
from ui.companion_slider import add_companion_slider
from ui.progress_panel import add_progress_panel
from ui.celebration_popup import add_celebration_popup
from ui.game_settings.settings_menu import add_settings_menu
from ui.custom_messagebox import CustomMessageBox as messagebox

logging.basicConfig(
    level=logging.DEBUG,  # Shows all log levels
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()  # Prints to console
    ]
)
logger = logging.getLogger('Main')

def _add_ai_coordinator(config_manager, dispatcher):
    try:
        provider = config_manager.get_llm_provider()
        api_key = config_manager.get_api_key()
        model = config_manager.get_model()
        coordinator = create_multi_agent_coordinator(dispatcher,
                                                     provider=provider,
                                                     model=model,
                                                     api_key=api_key)
        return coordinator
    except Exception as e:
        player_name = config_manager.get_player()[0]
        logger.error(f"Failed to initialize AI companion for player {player_name}: {e}", exc_info=True)

        return None

def _init_ai(config_manager, dispatcher):
    try:
        coordinator = _add_ai_coordinator(config_manager, dispatcher)

        if config_manager.get_ai_state() == "enabled":
            if coordinator:
                coordinator.set_as_active()
            logger.info("AI is enabled, showing ai mode message")
        else:
            logger.info("AI is disabled, showing classic mode message")
    except Exception as e:
        player_name = config_manager.get_player()[0]
        logger.error(f"Failed to initialize AI companion for player {player_name}: {e}", exc_info=True)

        messagebox.showwarning(
            "AI Unavailable - Switching to Classic Mode",
            f"Sorry {player_name}, the AI companion couldn't be initialized.\n\n"
            f"Error: {str(e)}\n\n"
            f"The game will continue in classic mode. You can try enabling "
            f"AI again through Settings → Game Settings.\n\n"
            f"Enjoy your game! 🎯"
        )

        return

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

def _create_header(header_frame, dispatcher, enable_slider):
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
    add_companion_slider(header_frame, dispatcher, enable_slider)

def _init_ui(root, config_manager, dispatcher):
    logger.info("Creating UI components")

    # Create layout containers
    header_frame, info_frame, game_frame = _create_layout_containers(root)

    # Setup components in their containers
    add_settings_menu(root, dispatcher)
    _create_header(header_frame, dispatcher, config_manager.get_ai_state() == "enabled")
    add_progress_panel(info_frame, dispatcher)
    add_toolbar_buttons(info_frame, dispatcher)
    add_game_board(game_frame, dispatcher)
    add_celebration_popup(root, dispatcher)
    add_chat_panel(game_frame, dispatcher, config_manager.get_ai_state() == "enabled")

    logger.info("Game components initialized")

def _center_window(root):
    """Center the main window on the screen"""
    # Update window to get actual dimensions
    root.update_idletasks()

    # Get window dimensions
    window_width = root.winfo_width()
    window_height = root.winfo_height()

    # Get screen dimensions
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    # Calculate center position
    x = (screen_width - window_width) // 2
    y = (screen_height - window_height) // 2

    # Apply position
    root.geometry(f"+{x}+{y}")
    logger.info(f"Main window centered at position ({x}, {y}) with size {window_width}x{window_height}")


def _on_window_close(root):
    """Handle window close event"""
    logger.info("Window close event triggered")
    try:
        # First, quit the mainloop to stop event processing
        root.quit()
        logger.info("Mainloop quit successfully")

        # Destroy the window
        root.destroy()
        logger.info("Window destroyed successfully")

    except Exception as e:
        logger.error(f"Error during window close: {e}", exc_info=True)
    finally:
        # Force terminate the application
        logger.info("Force terminating application")
        os._exit(0)

def main():
    logger.info("Starting AI Minesweeper application")

    dispatcher = EventDispatcher()

    game_config_manager = get_game_config_manager()
    game_config_manager.load_config()

    _init_ai(game_config_manager, dispatcher)

    # Create game window
    root = tk.Tk()
    root.title("AI Minesweeper")
    root.resizable(False, False)
    root.configure(bg='#F5F5F5')

    root.protocol("WM_DELETE_WINDOW", lambda: _on_window_close(root))

    logger.info("Main window created")

    _init_ui(root, game_config_manager, dispatcher)

    _center_window(root)

    game = MinesweeperGame(dispatcher)

    try:
        logger.info("Starting main application loop")
        root.mainloop()
        logger.info("Application closed normally")
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        messagebox.showerror("Error", f"Application error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()