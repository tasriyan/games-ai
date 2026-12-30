"""
The visitors' book: which nights were spent in the house and how they went, and the evenings that are still going on.
Kept in three_lies/save/visits.json, and written after everything that happens, so a closed window costs nothing.
"""
import datetime
import json
import logging
import os
import threading

from three_lies.house.nights import NIGHTS
from three_lies.house.rules import SIGNS, TIDE

logger = logging.getLogger(__name__)
VERSION = 1


def _count(value, most: int = 9999) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= most


def clean_entry(data) -> dict:
    """What the book says about a night, or {} when it doesn't hold together."""
    if not isinstance(data, dict) or not isinstance(data.get("won"), bool) or not _count(data.get("tries")) or data["tries"] < 1:
        return {}
    whole = {"asked": len(SIGNS), "proved": 3, "provable": 3, "tide": TIDE}
    if any(not _count(data.get(k), most) for k, most in whole.items()) or data["proved"] > data["provable"]:
        return {}
    return {"won": data["won"], "seen": data.get("seen") is True or data["won"], "tries": data["tries"], **{k: data[k] for k in whole}, "date": str(data.get("date") or "")[:10]}


class Book:
    def __init__(self, filename: str, today=datetime.date.today):
        self._filename, self._today, self._lock = filename, today, threading.RLock()
        self.nights = {}            # by number: won or not, whether the guest is known, how often it was tried, and how the best evening went
        self.going_on = {}          # by number: the evenings that aren't over, or whose last page hasn't been closed yet; see visit.py
        self.now = 0                # which of them the visitor was in last, or 0
        self._load()

    def _load(self):
        try:
            if not os.path.exists(self._filename):
                return
            with open(self._filename, "r", encoding="utf-8") as f:
                data = json.load(f) or {}
            for number in NIGHTS:
                entry = clean_entry((data.get("nights") or {}).get(str(number)))
                if entry:
                    self.nights[number] = entry
                evening = (data.get("going_on") or {}).get(str(number))
                if isinstance(evening, dict):
                    self.going_on[number] = evening
            self.now = data.get("now") if data.get("now") in self.going_on else 0
        except Exception as e:
            logger.error(f"The visitors' book could not be read: {e}")

    def save(self):
        with self._lock:
            data = {"version": VERSION, "nights": {str(n): e for n, e in sorted(self.nights.items())}, "going_on": {str(n): e for n, e in sorted(self.going_on.items())}, "now": self.now}
            try:
                os.makedirs(os.path.dirname(self._filename), exist_ok=True)
                with open(self._filename + ".new", "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=1, ensure_ascii=False)
                os.replace(self._filename + ".new", self._filename)      # a half-written book is worse than yesterday's
            except Exception as e:
                logger.error(f"The visitors' book could not be written: {e}")

    # ---- the nights

    def open_to(self, number: int) -> bool:
        """The first night is open to anybody, the next one to whoever has spent the one before in the house, won or lost."""
        return number in NIGHTS and (number == 1 or number - 1 in self.nights)

    def gone(self, besides: int = 0) -> list:
        """The guests who are known to have been there. He can't very well blame one of those again."""
        return [NIGHTS[n]["guest"] for n, e in self.nights.items() if e["seen"] and n != besides]

    def write_in(self, night, provable: int):
        """An evening is over. The book keeps the best one: an evening that was won, and of those the one with the least water."""
        with self._lock:
            before = self.nights.get(night.number)
            now = {"won": night.won, "seen": night.won, "tries": (before["tries"] if before else 0) + 1, "asked": len(night.said), "proved": len(night.right), "provable": provable,
                   "tide": night.tide, "date": self._today().isoformat()}
            if before and (before["won"], -before["tide"]) > (now["won"], -now["tide"]):
                now = {**before, "tries": now["tries"]}
            now["seen"] = now["seen"] or bool(before and before["seen"])
            self.nights[night.number] = now
            self.save()

    def was_shown(self, number: int):
        """The visitor has been told who it was without having let anybody out."""
        with self._lock:
            if number in self.nights:
                self.nights[number]["seen"] = True
                self.save()
