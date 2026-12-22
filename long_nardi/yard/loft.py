"""
The loft: one pigeon for every finished game, and the running score against each neighbour.
Kept in long_nardi/save/loft.json.

A bird is the record of its game: where your birds landed, which roofs the neighbour still held at
the end, how far ahead the winner finished, and the roll that opened the game. The page draws the
bird from that record. Your fifteen newest birds fly as your flock in the next game.
"""
import datetime
import json
import logging
import os
import re
import threading

from long_nardi.web.prefs import NEIGHBOUR_KEYS

logger = logging.getLogger(__name__)

VERSION = 1
MAX_BIRDS = 600
CALLS = ("Hep-yek", "Du-yek", "Dubara", "Se-yek", "Se-ba-du", "Du-se", "Char-yek", "Char-du", "Char-se", "Dort-char",
         "Panj-yek", "Panj-du", "Panj-se", "Panj-char", "Du-besh", "Shesh-yek", "Shesh-du", "Shesh-se", "Shesh-char",
         "Shesh-besh", "Du-shesh")

# Names the yard gives a bird when no model names it.
BIRD_NAMES = ("Apricot", "Tin Whistle", "Noon", "Halva", "Clothes-peg", "Chimney", "Kettle", "Little Fig", "Lavash",
              "Gutter", "Samovar", "Bicycle Bell", "Mulberry", "Saucer", "Zinc", "Raspberry", "Doorstep", "Thimble",
              "Quince", "Sparrowhawk", "Washday", "Pepper", "Walnut", "Dustpan", "Persimmon", "Late Tram", "Buttons",
              "Tarragon", "Rooftop", "Sugar Lump", "Old Radio", "Pomegranate", "Drainpipe", "Sesame", "Copper Pot",
              "Sunday", "Shoelace", "Basil", "Weathercock", "Teaspoon")
_NAME = re.compile(r"[A-Za-z][A-Za-z' -]{1,21}")


def clean_name(text) -> str:
    """A name a model offered, if it can be used: one to three plain words, at most 22 letters."""
    text = " ".join(str(text or "").replace("_", " ").split()).strip(" .,!?\"'“”‘’")
    if not _NAME.fullmatch(text) or len(text.split()) > 3:
        return ""
    return " ".join(word if word.isupper() and len(word) > 1 else word[:1].upper() + word[1:] for word in text.split())


def clean_record(data) -> dict:
    """The record of a finished game as the page sent it, or {} when it does not hold together."""
    if not isinstance(data, dict):
        return {}
    who, land, hers, margin, roll = data.get("who"), data.get("land"), data.get("hers"), data.get("margin"), data.get("roll")
    won, mars = data.get("won"), data.get("mars")
    if who not in NEIGHBOUR_KEYS or not isinstance(won, bool) or not isinstance(mars, bool):
        return {}
    if not isinstance(land, list) or len(land) != 25 or not isinstance(hers, list) or len(hers) != 25:
        return {}
    if any(not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= 200 for n in land):
        return {}
    if any(not isinstance(b, bool) for b in hers):
        return {}
    if isinstance(margin, bool) or not isinstance(margin, (int, float)) or not 0 <= margin <= 1:
        return {}
    return {"who": who, "won": won, "mars": mars, "margin": round(float(margin), 3),
            "land": [0] + land[1:], "hers": [False] + hers[1:], "roll": roll if roll in CALLS else ""}


class Loft:
    def __init__(self, filename: str, today=datetime.date.today):
        self._filename = filename
        self._today = today
        self._lock = threading.Lock()
        self._birds = []          # oldest first
        self._next_id = 1
        self._tally = {key: {"you": 0, "them": 0, "games": 0} for key in NEIGHBOUR_KEYS}
        self._recorded = []       # the games already hatched, so one game never leaves two birds
        self._load()

    def _load(self):
        try:
            if not os.path.exists(self._filename):
                return
            with open(self._filename, "r", encoding="utf-8") as f:
                data = json.load(f) or {}
            for entry in data.get("birds") or []:
                bird = clean_record(entry)
                number = entry.get("id") if isinstance(entry, dict) else None
                if not bird or not isinstance(number, int) or isinstance(number, bool) or number < 1:
                    continue
                bird.update({"id": number, "name": clean_name(entry.get("name")) or "Nameless",
                             "date": str(entry.get("date") or "")[:10], "by": "model" if entry.get("by") == "model" else "yard"})
                self._birds.append(bird)
                self._next_id = max(self._next_id, number + 1)
            for key in NEIGHBOUR_KEYS:
                entry = (data.get("tally") or {}).get(key) or {}
                self._tally[key] = {part: _count(entry.get(part)) for part in ("you", "them", "games")}
            self._recorded = [str(g)[:64] for g in (data.get("recorded") or [])][-200:]
        except Exception as e:
            logger.error(f"Error loading the loft: {e}")

    def all(self) -> dict:
        """Every bird, newest first, and the score against each neighbour."""
        with self._lock:
            return {"birds": [dict(bird) for bird in reversed(self._birds)],
                    "tally": {key: dict(entry) for key, entry in self._tally.items()}}

    def names(self) -> list:
        with self._lock:
            return [bird["name"] for bird in self._birds]

    def hatch(self, data, game_id="") -> dict:
        """A game has ended: count it and leave its bird in the loft. Returns {"ok", "bird", "again"}."""
        record = clean_record(data)
        if not record:
            return {"ok": False, "error": "That is not the record of a game."}
        game_id = str(game_id or "")[:64]
        with self._lock:
            if game_id and game_id in self._recorded:
                return {"ok": True, "again": True, "bird": None}
            if game_id:
                self._recorded = (self._recorded + [game_id])[-200:]
            taken = {bird["name"] for bird in self._birds}
            record.update({"id": self._next_id, "name": _spare_name(taken), "date": self._today().isoformat(), "by": "yard"})
            self._next_id += 1
            self._birds = (self._birds + [record])[-MAX_BIRDS:]
            entry = self._tally[record["who"]]
            entry["games"] += 1
            entry["you" if record["won"] else "them"] += 2 if record["mars"] else 1
            saved = self._save()
        if not saved:
            return {"ok": False, "error": "The loft could not be written."}
        return {"ok": True, "again": False, "bird": dict(record)}

    def rename(self, bird_id, name) -> dict:
        """Give a bird the name a model chose for it, if the name is usable and no other bird has it."""
        name = clean_name(name)
        with self._lock:
            bird = next((b for b in self._birds if b["id"] == bird_id), None)
            if bird is None:
                return {}
            if name and name.lower() not in {b["name"].lower() for b in self._birds if b is not bird}:
                bird["name"], bird["by"] = name, "model"
                self._save()
            return dict(bird)

    def find(self, bird_id) -> dict:
        with self._lock:
            return dict(next((b for b in self._birds if b["id"] == bird_id), {}))

    def score_sentence(self, who: str) -> str:
        """The score against this neighbour, as the neighbour would think it: "I" is the neighbour, "you" the player."""
        with self._lock:
            entry = dict(self._tally.get(who) or {})
        if not entry.get("games"):
            return "We have not finished a game together before."
        return (f"The score between us over {entry['games']} finished {'game' if entry['games'] == 1 else 'games'}: "
                f"I have {entry['them']} {'point' if entry['them'] == 1 else 'points'}, you have {entry['you']}.")

    def lead(self, who: str) -> str:
        """Who is ahead in the score against this neighbour: "me" (the neighbour), "you" (the player) or "even"."""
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
                json.dump({"version": VERSION, "tally": self._tally, "recorded": self._recorded, "birds": self._birds},
                          f, ensure_ascii=False, separators=(",", ":"))
            os.replace(temp, self._filename)
            return True
        except Exception as e:
            logger.error(f"Error saving the loft: {e}")
            return False


def _spare_name(taken: set) -> str:
    lowered = {name.lower() for name in taken}
    for round_number in range(1, 40):
        for name in BIRD_NAMES:
            candidate = name if round_number == 1 else f"{name} {_roman(round_number)}"
            if candidate.lower() not in lowered:
                return candidate
    return "Nameless"


def _roman(n: int) -> str:
    out = ""
    for value, letters in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out, n = out + letters, n - value
    return out


def _count(value) -> int:
    return int(value) if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 1000000 else 0
