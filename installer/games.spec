# PyInstaller recipe for all the games. Run it through build.py.
import os
import sys

sys.path.insert(0, SPECPATH)
from games import GAMES

ROOT = os.path.dirname(SPECPATH)
VERSION = os.environ["GAMES_AI_VERSION"]
MAC = sys.platform == "darwin"
os.makedirs(workpath, exist_ok=True)


def analyse(game):
    entry = os.path.join(workpath, f"start_{game.package}.py")
    with open(entry, "w", encoding="utf-8") as f:
        f.write("import sys\n"
                "from launcher import start\n"
                f"from {game.package}.main import main\n"
                + ("from ai_check import check_ai\n" if game.ai else "check_ai = None\n")
                + f"sys.exit(start({game.package!r}, main, check_ai))\n")
    datas = [(os.path.join(ROOT, game.package, "web", "static"), f"{game.package}/web/static")]
    hidden = [f"{game.package}.web.app"]
    if game.ai:     # Nine Moons takes its model from Minesweeper's providers
        hidden += ["minesweeper.ai.llm.provider_factory", "minesweeper.ai.multi_agents_coordinator"]
    if game.package == "minesweeper":
        datas += [(os.path.join(ROOT, "minesweeper", "setup", name), "minesweeper/setup")
                  for name in ("llm.json", "minesweeper_icon.ico")]
    return Analysis([entry], pathex=[ROOT, SPECPATH], datas=datas, hiddenimports=hidden,
                    excludes=["pytest", "IPython", "matplotlib", "PIL"])


def program(game, a):
    return EXE(PYZ(a.pure), a.scripts, exclude_binaries=True,
               name=game.slug if sys.platform.startswith("linux") else game.title,
               icon=os.path.join(SPECPATH, "icons", f"{game.package}.png"),
               console=False, upx=False, contents_directory="games-ai-files")


built = [(game, analyse(game)) for game in GAMES]
if MAC:
    # Each game is an application of its own.
    for game, a in built:
        BUNDLE(COLLECT(program(game, a), a.binaries, a.datas, name=game.slug, upx=False),
               name=f"{game.title}.app",
               icon=os.path.join(SPECPATH, "icons", f"{game.package}.png"),
               bundle_identifier=f"io.github.tasriyan.games-ai.{game.slug}",
               version=VERSION,
               # The window belongs to the browser, so the game itself has no place in the Dock.
               info_plist={"LSUIElement": True, "NSHighResolutionCapable": True})
else:
    # One folder: four programs that share their libraries.
    parts = []
    for game, a in built:
        parts += [program(game, a), a.binaries, a.datas]
    COLLECT(*parts, name="games-ai", upx=False)
