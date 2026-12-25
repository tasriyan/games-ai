"""
The album: every finished game, the score against each opponent, and the level each of them plays at.
Kept in thin_ice/save/album.json.

A game is kept as its moves. The page draws the trails those moves scored into the ice, which is the
picture in the album. The level follows the player: two losses running to the same opponent and they
play a notch gentler, two wins running and they sharpen.
"""
import datetime
import json
import logging
import os
import re
import threading

from thin_ice.web.prefs import OPPONENT_KEYS

logger = logging.getLogger(__name__)

VERSION = 1
MAX_GAMES = 400
MAX_PLIES = 600
MIN_PLIES = 6                 # anything shorter was not a game
LOWEST, HIGHEST = -2, 2       # levels: gentlest to sharpest, 0 is the opponent's own game
RESULTS = ("won", "lost", "draw")            # as the player saw it
HOWS = {"won": ("mate", "gaveup"), "lost": ("mate", "quit"), "draw": ("stalemate", "repetition", "fifty", "pieces")}
_MOVE = re.compile(r"[a-h][1-8][a-h][1-8][qrbn]?")
_NAME = re.compile(r"[A-Za-z][A-Za-z' -]{2,29}")

# Names the pond gives a game when no model names it.
GAME_NAMES = ("First Frost", "Pony Tracks", "The Long Crossing", "Lantern Hour", "Woodsmoke", "The Reed Corner",
              "Two Kettles", "Blue Afternoon", "Cold Hands", "The Jetty End", "Snow on the Pines", "Half Past Dusk",
              "Runner Marks", "The Slow Thaw", "Bobble Hats", "A Cup for the King", "Thin Sunday", "The Far Bank",
              "Mitten Weather", "Creaking Corner", "Late Light", "Hut on the Ice", "Tea at Four", "Crown and Scarf",
              "North Wind", "Fresh Powder", "The Quiet Reeds", "Sledge Lines", "Frozen Lace", "Kettle Steam",
              "Stars Under Ice", "The Short Day", "Borrowed Skates", "Ferry Rope", "Ink on Snow", "Blue Shadows",
              "Winter Fair", "Three Pines", "Candle End", "Hoarfrost")


def clean_name(text) -> str:
    """A name a model offered, if it can be used: one to four plain words, at most 30 letters."""
    text = " ".join(str(text or "").replace("_", " ").split()).strip(" .,!?\"'“”‘’")
    if not _NAME.fullmatch(text) or len(text.split()) > 4:
        return ""
    small = ("a", "an", "the", "of", "on", "in", "at", "for", "and", "to", "by", "under")
    words = text.split()
    return " ".join(word if word.isupper() and len(word) > 1 else word.lower() if i and word.lower() in small
                    else word[:1].upper() + word[1:] for i, word in enumerate(words))


def clean_record(data) -> dict:
    """The record of a finished game as the page sent it, or {} when it does not hold together."""
    if not isinstance(data, dict):
        return {}
    who, result, how, level, moves = data.get("who"), data.get("result"), data.get("how"), data.get("level"), data.get("moves")
    if who not in OPPONENT_KEYS or result not in RESULTS or how not in HOWS[result]:
        return {}
    if not isinstance(level, int) or isinstance(level, bool) or not LOWEST <= level <= HIGHEST:
        return {}
    if not isinstance(moves, list) or not MIN_PLIES <= len(moves) <= MAX_PLIES:
        return {}
    if any(not isinstance(move, str) or not _MOVE.fullmatch(move) for move in moves):
        return {}
    return {"who": who, "result": result, "how": how, "level": level, "moves": list(moves)}


class Album:
    def __init__(self, filename: str, today=datetime.date.today):
        self._filename = filename
        self._today = today
        self._lock = threading.Lock()
        self._games = []          # oldest first
        self._next_id = 1
        self._tally = {key: _fresh_tally() for key in OPPONENT_KEYS}
        self._recorded = []       # the games already kept, so one game is never kept twice
        self._load()

    def _load(self):
        try:
            if not os.path.exists(self._filename):
                return
            with open(self._filename, "r", encoding="utf-8") as f:
                data = json.load(f) or {}
            for entry in data.get("games") or []:
                game = clean_record(entry)
                number = entry.get("id") if isinstance(entry, dict) else None
                if not game or not isinstance(number, int) or isinstance(number, bool) or number < 1:
                    continue
                game.update({"id": number, "name": clean_name(entry.get("name")) or "Unnamed",
                             "date": str(entry.get("date") or "")[:10], "by": "model" if entry.get("by") == "model" else "pond"})
                self._games.append(game)
                self._next_id = max(self._next_id, number + 1)
            for key in OPPONENT_KEYS:
                entry = (data.get("tally") or {}).get(key) or {}
                tally = {part: _count(entry.get(part)) for part in ("games", "you", "them", "draws")}
                tally["run"] = _whole(entry.get("run"), -1, 1)
                tally["level"] = _whole(entry.get("level"), LOWEST, HIGHEST)
                self._tally[key] = tally
            self._recorded = [str(g)[:64] for g in (data.get("recorded") or [])][-200:]
        except Exception as e:
            logger.error(f"Error loading the album: {e}")

    def all(self) -> dict:
        """Every game, newest first, and the score and level against each opponent."""
        with self._lock:
            return {"games": [dict(game) for game in reversed(self._games)],
                    "tally": {key: dict(entry) for key, entry in self._tally.items()}}

    def names(self) -> list:
        with self._lock:
            return [game["name"] for game in self._games]

    def level(self, who: str) -> int:
        with self._lock:
            return self._tally[who]["level"]

    def keep(self, data, game_id="", pinned: bool = False) -> dict:
        """A game has ended: count it, keep it, and move the opponent's level if the results call for it.
        Returns {"ok", "game", "again", "moved"}; moved is -1 when they will play gentler, 1 sharper, 0 the same."""
        record = clean_record(data)
        if not record:
            return {"ok": False, "error": "That is not the record of a game."}
        game_id = str(game_id or "")[:64]
        with self._lock:
            if game_id and game_id in self._recorded:
                return {"ok": True, "again": True, "game": None, "moved": 0}
            if game_id:
                self._recorded = (self._recorded + [game_id])[-200:]
            taken = {game["name"] for game in self._games}
            record.update({"id": self._next_id, "name": _spare_name(taken), "date": self._today().isoformat(), "by": "pond"})
            self._next_id += 1
            self._games = (self._games + [record])[-MAX_GAMES:]
            entry = self._tally[record["who"]]
            entry["games"] += 1
            entry[{"won": "you", "lost": "them", "draw": "draws"}[record["result"]]] += 1
            moved = 0 if pinned else _follow(entry, record["result"])
            saved = self._save()
        if not saved:
            return {"ok": False, "error": "The album could not be written."}
        return {"ok": True, "again": False, "game": dict(record), "moved": moved}

    def set_level(self, who, level) -> bool:
        """Put an opponent's level where the player asks."""
        if who not in OPPONENT_KEYS or not isinstance(level, int) or isinstance(level, bool) or not LOWEST <= level <= HIGHEST:
            return False
        with self._lock:
            self._tally[who]["level"], self._tally[who]["run"] = level, 0
            return self._save()

    def rename(self, game_id, name) -> dict:
        """Give a game the name a model chose for it, if the name is usable and no other game has it."""
        name = clean_name(name)
        with self._lock:
            game = next((g for g in self._games if g["id"] == game_id), None)
            if game is None:
                return {}
            if name and name.lower() not in {g["name"].lower() for g in self._games if g is not game}:
                game["name"], game["by"] = name, "model"
                self._save()
            return dict(game)

    def find(self, game_id) -> dict:
        with self._lock:
            return dict(next((g for g in self._games if g["id"] == game_id), {}))

    def score_sentence(self, who: str) -> str:
        """The score against this opponent, as the opponent would think it: "I" is the opponent, "you" the player."""
        with self._lock:
            entry = dict(self._tally.get(who) or {})
        if not entry.get("games"):
            return "We have not finished a game together before."
        return (f"Of the {entry['games']} {'game' if entry['games'] == 1 else 'games'} we have finished, "
                f"I have won {entry['them']} and you have won {entry['you']}.")

    def lead(self, who: str) -> str:
        """Who is ahead in the score against this opponent: "me" (the opponent), "you" (the player) or "even"."""
        with self._lock:
            entry = dict(self._tally.get(who) or {})
        them, you = entry.get("them", 0), entry.get("you", 0)
        return "me" if them > you else "you" if you > them else "even"

    def _save(self) -> bool:
        """Call with the lock held."""
        try:
            os.makedirs(os.path.dirname(self._filename), exist_ok=True)
            temp = self._filename + ".tmp"
            with open(temp, "w", encoding="utf-8") as f:
                json.dump({"version": VERSION, "tally": self._tally, "recorded": self._recorded, "games": self._games},
                          f, ensure_ascii=False, separators=(",", ":"))
            os.replace(temp, self._filename)
            return True
        except Exception as e:
            logger.error(f"Error saving the album: {e}")
            return False


class ChoiceLog:
    """How each model has done at choosing from the slate, kept in thin_ice/save/choices.json so the numbers keep growing."""

    def __init__(self, filename: str):
        self._filename = filename
        self._lock = threading.Lock()
        self._models = {}
        try:
            if os.path.exists(filename):
                with open(filename, "r", encoding="utf-8") as f:
                    for name, entry in ((json.load(f) or {}).get("models") or {}).items():
                        if isinstance(name, str) and isinstance(entry, dict):
                            self._models[name[:80]] = {part: _count(entry.get(part)) for part in ("asked", "chose", "strongest", "late", "ms")}
        except Exception as e:
            logger.error(f"Error loading the choices: {e}")

    def all(self) -> dict:
        with self._lock:
            return {name: dict(entry) for name, entry in self._models.items()}

    def add(self, model: str, chose: bool, strongest: bool, late: bool, ms: int):
        """One turn on which the model was asked. chose: it named a move on the slate. strongest: that move was the rules' strongest."""
        if not model:
            return
        with self._lock:
            entry = self._models.setdefault(model[:80], {"asked": 0, "chose": 0, "strongest": 0, "late": 0, "ms": 0})
            entry["asked"] += 1
            entry["chose"] += 1 if chose else 0
            entry["strongest"] += 1 if chose and strongest else 0
            entry["late"] += 1 if late else 0
            entry["ms"] += max(0, int(ms)) if chose else 0
            try:
                os.makedirs(os.path.dirname(self._filename), exist_ok=True)
                temp = self._filename + ".tmp"
                with open(temp, "w", encoding="utf-8") as f:
                    json.dump({"version": VERSION, "models": self._models}, f, indent=2)
                os.replace(temp, self._filename)
            except Exception as e:
                logger.error(f"Error saving the choices: {e}")


def _fresh_tally() -> dict:
    return {"games": 0, "you": 0, "them": 0, "draws": 0, "run": 0, "level": 0}


def _follow(entry: dict, result: str) -> int:
    """Move the level after a result. run is 1 after a win that has not yet counted, -1 after such a loss."""
    if result == "draw":
        entry["run"] = 0
        return 0
    step = 1 if result == "won" else -1
    if entry["run"] != step:
        entry["run"] = step
        return 0
    entry["run"] = 0
    level = max(LOWEST, min(HIGHEST, entry["level"] + step))
    moved = level - entry["level"]
    entry["level"] = level
    return moved


def _spare_name(taken: set) -> str:
    lowered = {name.lower() for name in taken}
    for round_number in range(1, 40):
        for name in GAME_NAMES:
            candidate = name if round_number == 1 else f"{name} {_roman(round_number)}"
            if candidate.lower() not in lowered:
                return candidate
    return "Unnamed"


def _roman(n: int) -> str:
    out = ""
    for value, letters in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out, n = out + letters, n - value
    return out


def _count(value) -> int:
    return int(value) if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 10 ** 9 else 0


def _whole(value, low: int, high: int) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else 0
