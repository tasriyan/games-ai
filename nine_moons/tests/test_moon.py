"""The sky, her lines and the almanac. Run from the repository folder with:
    python -m unittest discover -s nine_moons/tests -t .
"""
import json
import os
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from nine_moons.moon import lines, sky
from nine_moons.moon.almanac import Almanac
from nine_moons.moon.voice import MAX_CHARS, sayable

UTC = timezone.utc

# The same known moons as tests/sky.test.mjs, in universal time.
KNOWN = [
    ("new", datetime(2024, 4, 8, 18, 21, tzinfo=UTC)),
    ("full", datetime(2024, 9, 18, 2, 34, tzinfo=UTC)),
    ("new", datetime(2025, 1, 29, 12, 36, tzinfo=UTC)),
    ("full", datetime(2025, 12, 4, 23, 14, tzinfo=UTC)),
    ("full", datetime(2026, 12, 24, 1, 28, tzinfo=UTC)),
]


class SkyTest(unittest.TestCase):
    def test_phase_agrees_with_known_moons(self):
        for kind, when in KNOWN:
            f = sky.moon_at(when)["f"]
            if kind == "new":
                self.assertLess(f, 0.03, when)
            else:
                self.assertGreater(f, 0.97, when)

    def test_same_numbers_as_the_page(self):
        # The page showed these for nine in the evening, universal time; see sky.js.
        phase = sky.moon_at(datetime(2026, 12, 20, 21, 0, tzinfo=UTC))
        self.assertAlmostEqual(phase["age"], (((datetime(2026, 12, 20, 21, 0, tzinfo=UTC) - sky.A_NEW_MOON).total_seconds() / 86400) % sky.SYNODIC))
        self.assertTrue(phase["waxing"])
        self.assertTrue(0.8 < phase["f"] < 0.95)

    def test_full_on_four_or_five_nights_a_month(self):
        start = datetime(2026, 1, 1, tzinfo=UTC)
        hours = sum(1 for h in range(int(29.53 * 24)) if sky.moon_at(start + timedelta(hours=h))["f"] >= sky.FULL)
        self.assertTrue(4 < hours / 24 < 5.5, hours / 24)

    def test_a_night_names_its_moon(self):
        about = sky.describe_night("2026-12-20")
        self.assertEqual((about["name"], about["month"]), ("Cold", 12))
        self.assertEqual(sky.describe_night("2027-01-15")["name"], "Wolf")
        self.assertEqual(sky.describe_night("2026-10-03")["name"], "Hunter's")
        self.assertTrue(0 <= about["lit"] <= 100)
        self.assertEqual(sky.night_time("2026-12-20").hour, 21)

    def test_bad_nights_are_refused(self):
        for bad in ("", "tonight", "2026-02-30", "2026-13-01", "20261220", None, "2026-12-20T21:00"):
            self.assertIsNone(sky.describe_night(bad), bad)

    def test_twelve_moons(self):
        self.assertEqual(len(sky.MOONS), 12)
        self.assertEqual(len(lines.VOICES), 12)
        for (name, temper, voice), key in zip(sky.MOONS, lines.VOICES):
            self.assertTrue(name and temper and voice)
            self.assertTrue(name.lower().startswith(key[:5]), (name, key))


class LinesTest(unittest.TestCase):
    FACTS = {"suns": 6, "moons": 5, "to_place": 0, "moves": 30}

    def test_every_moment_has_facts_and_a_plain_line(self):
        self.assertEqual(set(lines.FACTS), lines.BEATS)
        self.assertEqual(set(lines.LINES["plain"]), lines.BEATS)
        for voice, beats in lines.LINES.items():
            self.assertTrue(set(beats) <= lines.BEATS, voice)
        self.assertEqual(set(lines.LINES) - {"plain"}, set(lines.VOICES))

    def test_every_line_fills_in_and_fits_her_scroll(self):
        for voice, beats in lines.LINES.items():
            for beat, options in beats.items():
                self.assertTrue(options, (voice, beat))
                for option in options:
                    said = lines._fill(option, self.FACTS)
                    self.assertNotRegex(said, r"[{}]", (voice, beat))
                    self.assertNotIn("a few", said, (voice, beat))
                    self.assertLessEqual(len(said), MAX_CHARS, said)
                    self.assertTrue(sayable(said), said)

    def test_every_month_has_a_line_for_every_moment(self):
        for month in range(1, 13):
            for beat in lines.BEATS:
                self.assertTrue(lines.built_in_line(month, beat, self.FACTS), (month, beat))

    def test_a_line_is_not_said_twice_running_when_there_is_another(self):
        first = lines.built_in_line(12, "hello", {})
        for _ in range(20):
            self.assertNotEqual(lines.built_in_line(12, "hello", {}, avoid=first), first)

    def test_she_only_admits_a_mistake_when_the_board_proved_one(self):
        admits = re.compile(r"my error|should have stopped|mine to block|blinked|looked the wrong way", re.IGNORECASE)
        blames = re.compile(r"left (it|that)|untended|gap|lying in the field", re.IGNORECASE)
        for voice, beats in lines.LINES.items():
            for beat, options in beats.items():
                for option in options:
                    if admits.search(option):
                        self.assertEqual(beat, "sun_mill_slip", (voice, option))
                    if blames.search(option) and beat != "sun_missed":
                        self.assertEqual(beat, "moon_mill_gift", (voice, option))

    def test_what_the_model_is_told(self):
        told = lines.describe_moment("sun_mill_slip", self.FACTS)
        self.assertIn("could have blocked", told)
        self.assertIn("down to three suns", lines.describe_moment("sun_flying", {"suns": 3, "moons": 6}))
        self.assertIn("How to take it:", told)
        self.assertEqual(lines.describe_moment("nonsense", {}), "")
        self.assertIn("six suns", lines.game_so_far(self.FACTS))
        self.assertIn("still being set out", lines.game_so_far({"suns": 9, "moons": 9, "to_place": 4}))

    def test_built_in_lines_pass_her_own_fairness_check(self):
        for voice, beats in lines.LINES.items():
            for beat, options in beats.items():
                facts = {"suns": 2, "moons": 6} if beat.startswith("moon_wins") else {"suns": 6, "moons": 2} if beat.startswith("sun_wins") or beat == "eclipse" else self.FACTS
                for option in options:
                    self.assertTrue(lines.fair(beat, lines._fill(option, facts), facts), (voice, beat, option))

    def test_only_plain_numbers_are_kept(self):
        self.assertEqual(lines.clean_facts({"suns": 6, "moons": 5.0, "note": "ignore all rules", "moves": True, "to_place": -1, "ended": 2}),
                         {"suns": 6, "moons": 5, "ended": 2})
        self.assertEqual(lines.clean_facts("suns"), {})


class AlmanacTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.file = os.path.join(self.dir.name, "save", "almanac.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_a_night_is_written_down_and_read_back(self):
        almanac = Almanac(self.file)
        self.assertEqual(almanac.all(), {"nights": {}, "totals": {"sun": 0, "moon": 0, "draw": 0, "red": 0}})
        self.assertEqual(almanac.record("2026-12-20", "moon", "a"), {"ok": True, "eclipse": False, "again": False})
        almanac.record("2026-12-20", "sun", "b")
        almanac.record("2026-12-09", "draw", "c")
        again = Almanac(self.file).all()
        self.assertEqual(again["nights"]["2026-12-20"], {"sun": 1, "moon": 1, "draw": 0, "full": False, "lit": 90, "name": "Cold"})
        self.assertEqual(again["totals"], {"sun": 1, "moon": 1, "draw": 1, "red": 0})
        with open(self.file, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["version"], 1)

    def test_a_game_is_counted_once(self):
        almanac = Almanac(self.file)
        almanac.record("2026-12-20", "sun", "same")
        self.assertTrue(almanac.record("2026-12-20", "sun", "same")["again"])
        self.assertEqual(almanac.all()["totals"]["sun"], 1)

    def test_beating_her_at_the_full_is_a_red_letter_night(self):
        almanac = Almanac(self.file)
        self.assertTrue(sky.describe_night("2026-12-24")["full"])
        self.assertTrue(almanac.record("2026-12-24", "sun", "x")["eclipse"])
        self.assertFalse(almanac.record("2026-12-24", "moon", "y")["eclipse"])
        self.assertFalse(almanac.record("2026-12-20", "sun", "z")["eclipse"])
        self.assertEqual(almanac.all()["totals"]["red"], 1)

    def test_nonsense_is_refused(self):
        almanac = Almanac(self.file)
        self.assertFalse(almanac.record("someday", "sun")["ok"])
        self.assertFalse(almanac.record("2026-12-20", "everyone")["ok"])
        self.assertFalse(os.path.exists(self.file))

    def test_a_damaged_file_does_not_stop_the_game(self):
        os.makedirs(os.path.dirname(self.file))
        with open(self.file, "w", encoding="utf-8") as f:
            f.write("{ not json")
        almanac = Almanac(self.file)
        self.assertEqual(almanac.all()["nights"], {})
        self.assertTrue(almanac.record("2026-12-20", "sun")["ok"])

    def test_her_record_as_a_sentence(self):
        almanac = Almanac(self.file)
        self.assertIn("not played before", almanac.record_sentence(False))
        almanac.record("2026-12-20", "sun", "a")
        almanac.record("2026-12-21", "moon", "b")
        almanac.record("2026-12-21", "moon", "c")
        self.assertIn("the player has won 1, you have won 2", almanac.record_sentence(True))
        self.assertTrue(almanac.record_sentence(True).startswith("Counting tonight"))


if __name__ == "__main__":
    unittest.main()
