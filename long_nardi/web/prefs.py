"""Small choices The Pigeon Yard remembers between sessions, kept in long_nardi/save/prefs.json."""
import json
import logging
import os
import re

logger = logging.getLogger(__name__)

NEIGHBOUR_KEYS = ("tamar", "rashid", "ashot")

DEFAULTS = {
    "sound": False,        # wings, tin and dice
    "model": True,         # an AI model picks the neighbour's move and writes the lines; off means the yard's own rules
    "model_name": "",      # which Ollama model; empty means the yard picks one
    "neighbour": "tamar",  # who sits across the yard
    "game": "own",         # how far from the strongest move the neighbour may stray: own (their habit), tight or loose
}


def _fits(key: str, value) -> bool:
    if key in ("sound", "model"):
        return isinstance(value, bool)
    if key == "model_name":
        return isinstance(value, str) and ".." not in value and re.fullmatch(r"(?:[A-Za-z0-9][A-Za-z0-9._:/-]{0,79})?", value) is not None
    if key == "neighbour":
        return value in NEIGHBOUR_KEYS
    if key == "game":
        return value in ("own", "tight", "loose")
    return False


class Prefs:
    def __init__(self, filename: str):
        self._filename = filename
        self._values = dict(DEFAULTS)
        try:
            if os.path.exists(self._filename):
                with open(self._filename, "r", encoding="utf-8") as f:
                    self.update(json.load(f), save=False)
        except Exception as e:
            logger.error(f"Error loading preferences: {e}")

    def all(self) -> dict:
        return dict(self._values)

    def get(self, key: str):
        return self._values[key]

    def update(self, changes, save: bool = True) -> dict:
        """Take the changes that make sense, ignore the rest."""
        if isinstance(changes, dict):
            for key, value in changes.items():
                if key in DEFAULTS and _fits(key, value):
                    self._values[key] = value
            if save:
                self._save()
        return self.all()

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self._filename), exist_ok=True)
            with open(self._filename, "w", encoding="utf-8") as f:
                json.dump(self._values, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving preferences: {e}")
