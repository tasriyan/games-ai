"""Small choices Nine Moons remembers between sessions, kept in nine_moons/save/prefs.json."""
import json
import logging
import os

logger = logging.getLogger(__name__)

DEFAULTS = {
    "sound": False,    # sound effects
    "flying": True,    # a side down to three pieces may jump to any empty point
    "model": True,     # her words are written by the AI model (when one is set up); off means built-in lines
}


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
                if key in DEFAULTS and isinstance(value, bool):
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
