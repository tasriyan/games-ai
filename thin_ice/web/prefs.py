"""Small choices Thin Ice remembers between sessions, kept in thin_ice/save/prefs.json."""
import json
import logging
import os
import re

logger = logging.getLogger(__name__)

OPPONENT_KEYS = ("nils", "greta", "ferryman")

DEFAULTS = {
    "model": True,       # an AI model picks the opponent's move and writes the lines; off means the pond's own rules
    "model_name": "",    # which Ollama model; empty means the pond picks one
    "who": "nils",       # who stands on the far bank
    "read": "both",      # whose thin ice is drawn: both, mine or off
    "pin": False,        # keep every opponent's level where it is, whatever the results
}


def _fits(key: str, value) -> bool:
    if key in ("model", "pin"):
        return isinstance(value, bool)
    if key == "model_name":
        return isinstance(value, str) and ".." not in value and re.fullmatch(r"(?:[A-Za-z0-9][A-Za-z0-9._:/-]{0,79})?", value) is not None
    if key == "who":
        return value in OPPONENT_KEYS
    if key == "read":
        return value in ("both", "mine", "off")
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
