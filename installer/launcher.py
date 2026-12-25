"""
How an installed game starts. An installed game must not write next to its own program files, so its saves
and its log go to the player's own folder:

    Windows   %APPDATA%\\Games-AI\\<game>
    macOS     ~/Library/Application Support/Games-AI/<game>
    Linux     ~/.local/share/games-ai/<game>

GAMES_AI_HOME, when set, is used in place of the Games-AI folder.
"""
import os
import sys

LOG_LIMIT = 1024 * 1024


def data_home() -> str:
    if os.environ.get("GAMES_AI_HOME"):
        return os.path.abspath(os.environ["GAMES_AI_HOME"])
    home = os.path.expanduser("~")
    if sys.platform == "win32":
        return os.path.join(os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming"), "Games-AI")
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Application Support", "Games-AI")
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share"), "games-ai")


def _log_to(folder: str):
    """A game started from a menu has no console. Keep what it says in game.log."""
    if sys.stderr is not None and sys.stderr.isatty():
        return
    path = os.path.join(folder, "game.log")
    full = os.path.exists(path) and os.path.getsize(path) > LOG_LIMIT
    sys.stdout = sys.stderr = open(path, "w" if full else "a", encoding="utf-8", buffering=1)


def _restore_library_path():
    """PyInstaller points LD_LIBRARY_PATH at the game's own libraries. A browser started by the game must not
    inherit that, or it loads the wrong ones."""
    if sys.platform.startswith("linux"):
        original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
        if original:
            os.environ["LD_LIBRARY_PATH"] = original
        else:
            os.environ.pop("LD_LIBRARY_PATH", None)


def start(package: str, main, check_ai=None) -> int:
    home = data_home()
    folder = os.path.join(home, package)
    os.makedirs(folder, exist_ok=True)
    _log_to(folder)
    _restore_library_path()

    args = sys.argv[1:]
    if check_ai and args == ["--check-ai"]:
        return check_ai()
    defaults = ["--save-dir", folder]
    if package in ("nine_moons", "long_nardi"):     # these two can borrow the model chosen in Minesweeper
        defaults += ["--ai-settings", os.path.join(home, "minesweeper", "game.json")]
    return main(defaults + args)    # what the player typed comes last, so it wins
