"""
Thin Ice: chess on a frozen pond, against one of three locals whose moves a small local AI model
picks from the ones the rules put on a slate.

    python -m thin_ice.main      the game, in a window of its own

Run it from the folder that holds thin_ice.
"""
import argparse
import logging
import os
import sys

logger = logging.getLogger("ThinIce")


def main(argv=None) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(
        prog="python -m thin_ice.main",
        description="Thin Ice: chess on a frozen pond. A piece that can be taken for nothing stands on cracked ice, "
                    "and a small local AI model picks the opponent's move from the ones the rules allow.")
    parser.add_argument("--port", type=int, default=47630, help="local port for the game (default 47630)")
    parser.add_argument("--no-browser", action="store_true",
                        help="do not open a window; print the address and keep running until Ctrl+C")
    parser.add_argument("--stay", action="store_true", help="keep running after the game window is closed")
    parser.add_argument("--save-dir", default=os.path.join(here, "save"),
                        help="folder for album.json, choices.json and prefs.json (default: thin_ice/save)")
    parser.add_argument("--ollama", default="http://127.0.0.1:11434",
                        help="where Ollama is listening (default http://127.0.0.1:11434)")
    parser.add_argument("--deadline", type=float, default=5.0,
                        help="seconds the opponent may wait for the model before the pond's own rules "
                             "choose the move (default 5)")
    parser.add_argument("--verbose", action="store_true", help="print debug logging")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                        handlers=[logging.StreamHandler()])
    logger.info("Starting Thin Ice")

    from thin_ice.web.app import PondApp

    app = PondApp(os.path.abspath(args.save_dir),
                  port=args.port,
                  open_browser=not args.no_browser,
                  auto_exit=not (args.stay or args.no_browser),
                  ollama_url=args.ollama,
                  deadline=max(0.5, min(60.0, args.deadline)))
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
