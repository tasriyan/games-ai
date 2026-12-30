"""
Three Lies: a house on stilts far out on the sand, a keeper who won't say whom he has upstairs, and three nights to find out.
He is played by a small local AI model, and the rules decide what he may say.

    python -m three_lies.main      the game, in a window of its own

Run it from the folder that holds three_lies.
"""
import argparse
import logging
import os
import sys

logger = logging.getLogger("ThreeLies")


def main(argv=None) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(
        prog="python -m three_lies.main",
        description="Three Lies: find out who is upstairs before the tide is in. The keeper answers four questions, and three "
                    "of the answers are lies. A small local AI model picks whom he blames and puts his answers into words.")
    parser.add_argument("--port", type=int, default=47640, help="local port for the game (default 47640)")
    parser.add_argument("--no-browser", action="store_true", help="do not open a window; print the address and keep running until Ctrl+C")
    parser.add_argument("--stay", action="store_true", help="keep running after the game window is closed")
    parser.add_argument("--save-dir", default=os.path.join(here, "save"), help="folder for visits.json and prefs.json (default: three_lies/save)")
    parser.add_argument("--ollama", default="http://127.0.0.1:11434", help="where Ollama is listening (default http://127.0.0.1:11434)")
    parser.add_argument("--deadline", type=float, default=5.0, help="seconds the keeper may think before he says a line that was written for him (default 5)")
    parser.add_argument("--verbose", action="store_true", help="print debug logging")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                        handlers=[logging.StreamHandler()])
    logger.info("Starting Three Lies")

    from three_lies.web.app import HouseApp

    app = HouseApp(os.path.abspath(args.save_dir), port=args.port, open_browser=not args.no_browser, auto_exit=not (args.stay or args.no_browser),
                   ollama_url=args.ollama, deadline=max(0.5, min(60.0, args.deadline)))
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
