import logging
import os
import sys
import tkinter as tk
from tkinter import messagebox

from minesweeper.game.event_dispatcher import EventDispatcher
from minesweeper.game.game import MinesweeperGame
from minesweeper.game.initialization import initialize_managers
from minesweeper.ai.initialization import initialize_ai
from minesweeper.ui.initialization import initialize_ui

from minesweeper.ui.custom_messagebox import CustomMessageBox as messagebox

logging.basicConfig(
    level=logging.DEBUG,  # Shows all log levels
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()  # Prints to console
    ]
)
logger = logging.getLogger('Main')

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

    main_dir = os.path.dirname(os.path.abspath(__file__))
    llm_mgr, game_mgr, scores_mgr = initialize_managers(main_dir)
    ai_mgr = initialize_ai(dispatcher, game_mgr, scores_mgr)

    # Create game window
    root = tk.Tk()
    root.title("AI Minesweeper")
    root.resizable(False, False)
    root.configure(bg='#F5F5F5')

    root.protocol("WM_DELETE_WINDOW", lambda: _on_window_close(root))

    logger.info("Main window created")

    initialize_ui(root, dispatcher, game_mgr, llm_mgr)

    _center_window(root)

    minesweeper = MinesweeperGame(dispatcher)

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