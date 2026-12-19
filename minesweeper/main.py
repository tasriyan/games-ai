"""
AI Minesweeper.

    python -m minesweeper.main             the hotel screen, in a window of its own
    python -m minesweeper.main --classic   the original Tk window
"""
import argparse
import logging
import os
import sys

logger = logging.getLogger('Main')


def _setup_logging(level):
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler()  # Prints to console
        ]
    )


# ---------------------------------------------------------------- the hotel screen

def run_hotel(args) -> int:
    logger.info("Starting AI Minesweeper (hotel screen)")

    from minesweeper.game.event_dispatcher import EventDispatcher
    from minesweeper.game.initialization import initialize_managers
    from minesweeper.web.app import HotelApp

    dispatcher = EventDispatcher()

    main_dir = os.path.dirname(os.path.abspath(__file__))
    llm_mgr, game_mgr, scores_mgr = initialize_managers(main_dir, args.save_dir)
    save_dir = os.path.dirname(os.path.abspath(game_mgr.config_file))

    app = HotelApp(dispatcher, llm_mgr, game_mgr, scores_mgr, save_dir,
                   port=args.port,
                   open_browser=not args.no_browser,
                   auto_exit=not (args.stay or args.no_browser))
    return app.run()


# ---------------------------------------------------------------- the original Tk window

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

def run_classic(args) -> int:
    logger.info("Starting AI Minesweeper application")

    import tkinter as tk

    from minesweeper.game.event_dispatcher import EventDispatcher
    from minesweeper.game.game import MinesweeperGame
    from minesweeper.game.initialization import initialize_managers
    from minesweeper.ai.initialization import initialize_ai
    from minesweeper.ui.initialization import initialize_ui
    from minesweeper.ui.custom_messagebox import CustomMessageBox as messagebox

    dispatcher = EventDispatcher()

    main_dir = os.path.dirname(os.path.abspath(__file__))
    llm_mgr, game_mgr, scores_mgr = initialize_managers(main_dir, args.save_dir)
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
        return 1
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m minesweeper.main",
        description="AI Minesweeper: the hotel at night, with a companion who watches you play.")
    parser.add_argument("--classic", action="store_true", help="open the original Tk window instead of the hotel")
    parser.add_argument("--port", type=int, default=47613, help="local port for the hotel screen (default 47613)")
    parser.add_argument("--no-browser", action="store_true",
                        help="do not open a window; print the address and keep running until Ctrl+C")
    parser.add_argument("--stay", action="store_true", help="keep running after the game window is closed")
    parser.add_argument("--save-dir", default=None,
                        help="folder for game.json, scores.json and hotel.json (default: minesweeper/save)")
    parser.add_argument("--verbose", action="store_true", help="print debug logging")
    args = parser.parse_args(argv)

    if args.classic:
        _setup_logging(logging.DEBUG)  # as it always was
        return run_classic(args)

    _setup_logging(logging.DEBUG if args.verbose else logging.INFO)
    return run_hotel(args)


if __name__ == "__main__":
    sys.exit(main())
