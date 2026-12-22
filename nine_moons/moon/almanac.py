"""
The almanac: one entry for each night you have played, kept in nine_moons/save/almanac.json.

A night is the moon you chose to face, named by its date. You may play a night more than once;
the entry counts how each game went. Whether she was full is worked out here, not taken from the page.
"""
import json
import logging
import os
import threading

from nine_moons.moon.sky import describe_night

logger = logging.getLogger(__name__)

RESULTS = ("sun", "moon", "draw")   # you won, she won, nobody did
VERSION = 1


class Almanac:
    def __init__(self, filename: str):
        self._filename = filename
        self._lock = threading.Lock()
        self._nights = {}
        self._recorded = []   # the games already written down, so one game is never counted twice
        self._load()

    def _load(self):
        try:
            if os.path.exists(self._filename):
                with open(self._filename, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for night, entry in (data.get("nights") or {}).items():
                    about = describe_night(night)
                    if about is None or not isinstance(entry, dict):
                        continue
                    self._nights[night] = {
                        "sun": _count(entry.get("sun")), "moon": _count(entry.get("moon")), "draw": _count(entry.get("draw")),
                        "full": bool(entry.get("full", about["full"])),
                        "lit": int(entry.get("lit", about["lit"])),
                        "name": str(entry.get("name", about["name"]))[:20],
                    }
        except Exception as e:
            logger.error(f"Error loading the almanac: {e}")

    def all(self) -> dict:
        """Every night played, and the running totals."""
        with self._lock:
            nights = {night: dict(entry) for night, entry in self._nights.items()}
        totals = {"sun": 0, "moon": 0, "draw": 0, "red": 0}
        for entry in nights.values():
            for key in RESULTS:
                totals[key] += entry[key]
            if entry["full"] and entry["sun"]:
                totals["red"] += 1
        return {"nights": nights, "totals": totals}

    def record(self, night: str, result: str, game_id: str = "") -> dict:
        """Write down how a game ended. Returns {"ok", "eclipse", "again"}; again means it was already written."""
        about = describe_night(night)
        if about is None:
            return {"ok": False, "error": "That is not a night."}
        if result not in RESULTS:
            return {"ok": False, "error": "Unknown result."}
        game_id = str(game_id or "")[:64]
        with self._lock:
            if game_id and game_id in self._recorded:
                return {"ok": True, "eclipse": False, "again": True}
            if game_id:
                self._recorded = (self._recorded + [game_id])[-200:]
            entry = self._nights.setdefault(night, {
                "sun": 0, "moon": 0, "draw": 0, "full": about["full"], "lit": about["lit"], "name": about["name"]})
            entry[result] += 1
            saved = self._save()
        if not saved:
            return {"ok": False, "error": "The almanac could not be written."}
        return {"ok": True, "eclipse": bool(about["full"] and result == "sun"), "again": False}

    def record_sentence(self, counting_tonight: bool) -> str:
        """Her record against the player, as a sentence the model can be told."""
        totals = self.all()["totals"]
        played = totals["sun"] + totals["moon"] + totals["draw"]
        if played == 0:
            return "The two of you have not played before."
        parts = [f"the player has won {totals['sun']}", f"you have won {totals['moon']}"]
        if totals["draw"]:
            parts.append(f"{totals['draw']} ended in a draw")
        start = "Counting tonight, of all the games in your almanac" if counting_tonight else "Of the games in your almanac before this one"
        return f"{start}: {', '.join(parts)}."

    def _save(self) -> bool:
        try:
            os.makedirs(os.path.dirname(self._filename), exist_ok=True)
            temp = self._filename + ".tmp"
            with open(temp, "w", encoding="utf-8") as f:
                json.dump({"version": VERSION, "nights": dict(sorted(self._nights.items()))}, f, indent=2, ensure_ascii=False)
            os.replace(temp, self._filename)
            return True
        except Exception as e:
            logger.error(f"Error saving the almanac: {e}")
            return False


def _count(value) -> int:
    return int(value) if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 100000 else 0
