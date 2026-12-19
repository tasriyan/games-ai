"""Small choices the hotel screen remembers between sessions (sound, board size, house rules)."""
import json
import logging
import os

logger = logging.getLogger(__name__)

# Board sizes on offer: key -> (width, height, mines)
SIZES = {
    "9x9x10": (9, 9, 10),
    "16x16x40": (16, 16, 40),
    "30x16x99": (30, 16, 99),
}
SKIES = ("night", "golden", "snow", "rain", "carnival")

DEFAULTS = {
    "sound": True,          # sound effects
    "chord": True,          # click an open number to open its neighbours once enough curtains are up
    "first_area": False,    # first click always opens an area (changes how ghosts are placed)
    "flag_mode": False,     # a plain click hangs a curtain (for touch screens)
    "size": "16x16x40",
    "sky": "night",
}


class HotelPrefs:
    def __init__(self, filename: str):
        self._filename = filename
        self._values = dict(DEFAULTS)
        self._load()

    def _load(self):
        try:
            if os.path.exists(self._filename):
                with open(self._filename, 'r', encoding='utf-8') as f:
                    self.update(json.load(f), save=False)
        except Exception as e:
            logger.error(f"Error loading hotel preferences: {e}")

    def all(self) -> dict:
        return dict(self._values)

    def get(self, key: str):
        return self._values[key]

    def update(self, changes: dict, save: bool = True) -> dict:
        """Take the changes that make sense, ignore the rest."""
        if not isinstance(changes, dict):
            return self.all()
        for key, value in changes.items():
            if key not in DEFAULTS:
                continue
            if isinstance(DEFAULTS[key], bool):
                if isinstance(value, bool):
                    self._values[key] = value
            elif key == "size":
                if value in SIZES:
                    self._values[key] = value
            elif key == "sky":
                if value in SKIES:
                    self._values[key] = value
        if save:
            self._save()
        return self.all()

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self._filename), exist_ok=True)
            with open(self._filename, 'w', encoding='utf-8') as f:
                json.dump(self._values, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving hotel preferences: {e}")
