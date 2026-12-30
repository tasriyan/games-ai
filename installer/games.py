"""The games that go into the installers. Everything else in this folder reads this list."""
from collections import namedtuple

APP_NAME = "Games-AI"

# package: the Python package. slug: the command name on Linux. ai: brings the AI libraries along.
Game = namedtuple("Game", "package title slug about ai")

GAMES = [
    Game("minesweeper", "Minesweeper", "minesweeper", "Minesweeper in a haunted hotel at night", True),
    Game("nine_moons", "Nine Moons", "nine-moons", "Nine Men's Morris, the Sun against the Moon", True),
    Game("long_nardi", "The Pigeon Yard", "pigeon-yard", "Long nardi flown by pigeons", False),
    Game("thin_ice", "Thin Ice", "thin-ice", "Chess on a frozen pond", False),
    Game("three_lies", "Three Lies", "three-lies", "A house on stilts and a keeper who lies about his guest", False),
]
