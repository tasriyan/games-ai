"""
The Pigeon Yard: long nardi, flown by pigeons over a courtyard, against a neighbour who talks.

    python -m long_nardi.main      the game, in a window of its own

Run it from the folder that holds both long_nardi and minesweeper.
"""
import argparse
import logging
import os
import sys

logger = logging.getLogger("PigeonYard")


def main(argv=None) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(
        prog="python -m long_nardi.main",
        description="The Pigeon Yard: long nardi with pigeons for checkers, against a neighbour whose moves "
                    "a small local AI model picks from the ones the rules allow.")
    parser.add_argument("--port", type=int, default=47620, help="local port for the game (default 47620)")
    parser.add_argument("--no-browser", action="store_true",
                        help="do not open a window; print the address and keep running until Ctrl+C")
    parser.add_argument("--stay", action="store_true", help="keep running after the game window is closed")
    parser.add_argument("--save-dir", default=os.path.join(here, "save"),
                        help="folder for loft.json and prefs.json (default: long_nardi/save)")
    parser.add_argument("--ollama", default="http://127.0.0.1:11434",
                        help="where Ollama is listening (default http://127.0.0.1:11434)")
    parser.add_argument("--ai-settings", default=os.path.join(here, "..", "minesweeper", "save", "game.json"),
                        help="the AI Minesweeper settings file; its Ollama model is used when you have not "
                             "picked one in the yard (it is only read)")
    parser.add_argument("--deadline", type=float, default=4.0,
                        help="seconds the neighbour may wait for the model before the yard's own rules "
                             "choose the move (default 4)")
    parser.add_argument("--verbose", action="store_true", help="print debug logging")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                        handlers=[logging.StreamHandler()])
    logger.info("Starting The Pigeon Yard")

    from long_nardi.web.app import YardApp

    app = YardApp(os.path.abspath(args.save_dir), os.path.abspath(args.ai_settings),
                  port=args.port,
                  open_browser=not args.no_browser,
                  auto_exit=not (args.stay or args.no_browser),
                  ollama_url=args.ollama,
                  deadline=max(0.5, min(60.0, args.deadline)))
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
