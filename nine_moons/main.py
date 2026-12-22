"""
Nine Moons: Nine Men's Morris, played as the Sun against the Moon.

    python -m nine_moons.main      the game, in a window of its own

Run it from the folder that holds both nine_moons and minesweeper.
"""
import argparse
import logging
import os
import sys

logger = logging.getLogger("NineMoons")


def main(argv=None) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(
        prog="python -m nine_moons.main",
        description="Nine Moons: play the Sun against the Moon, who is as sharp as tonight's real moon is full.")
    parser.add_argument("--port", type=int, default=47619, help="local port for the game (default 47619)")
    parser.add_argument("--no-browser", action="store_true",
                        help="do not open a window; print the address and keep running until Ctrl+C")
    parser.add_argument("--stay", action="store_true", help="keep running after the game window is closed")
    parser.add_argument("--save-dir", default=os.path.join(here, "save"),
                        help="folder for almanac.json and prefs.json (default: nine_moons/save)")
    parser.add_argument("--ai-settings", default=os.path.join(here, "..", "minesweeper", "save", "game.json"),
                        help="the AI Minesweeper settings file to take the AI model from (it is only read)")
    parser.add_argument("--verbose", action="store_true", help="print debug logging")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                        handlers=[logging.StreamHandler()])
    logger.info("Starting Nine Moons")

    from nine_moons.web.app import MoonApp

    app = MoonApp(os.path.abspath(args.save_dir), os.path.abspath(args.ai_settings),
                  port=args.port,
                  open_browser=not args.no_browser,
                  auto_exit=not (args.stay or args.no_browser))
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
