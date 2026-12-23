"""The album of finished games, the score against each opponent, the level that follows it, and the log of the model's choices."""
import datetime
import json
import os
import tempfile
import unittest

from thin_ice.bank.album import GAME_NAMES, Album, ChoiceLog, clean_name, clean_record
from thin_ice.tests.fakes import record


class AlbumCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.file = os.path.join(self.dir.name, "save", "album.json")
        self.album = Album(self.file, today=lambda: datetime.date(2026, 12, 22))

    def play(self, *results, who="nils", pinned=False):
        moved = []
        for i, result in enumerate(results):
            moved.append(self.album.keep(record(who, result), f"{who}-{len(self.album.names())}-{i}", pinned=pinned)["moved"])
        return moved


class RecordTest(unittest.TestCase):
    def test_a_record_has_to_hold_together(self):
        good = record()
        self.assertEqual(clean_record(good), good)
        self.assertEqual(clean_record({**good, "extra": "ignored"}), good)
        for bad in ({**good, "who": "stranger"}, {**good, "result": "abandoned"}, {**good, "how": "quit"}, {**good, "level": 3},
                    {**good, "level": True}, {**good, "level": "0"}, {**good, "moves": good["moves"][:5]}, {**good, "moves": ["e2e4"] * 601},
                    {**good, "moves": good["moves"][:-1] + ["e2-e4"]}, {**good, "moves": good["moves"][:-1] + [None]},
                    {**good, "moves": "e2e4 e7e5"}, None, [], "a game"):
            self.assertEqual(clean_record(bad), {}, bad)
        self.assertTrue(clean_record(record(result="lost", how="quit")))
        self.assertTrue(clean_record(record(result="won", how="gaveup")))
        self.assertTrue(clean_record(record(result="draw", how="repetition")))
        self.assertEqual(clean_record(record(result="draw", how="mate")), {})
        self.assertTrue(clean_record({**good, "moves": good["moves"][:-1] + ["a7a8q"]}), "a pawn that crossed says what it became")

    def test_a_name_is_a_few_plain_words(self):
        self.assertEqual(clean_name("  lanterns on the bank "), "Lanterns on the Bank")
        self.assertEqual(clean_name('"Snow_on Pines."'), "Snow on Pines")
        self.assertEqual(clean_name("the thaw"), "The Thaw")
        self.assertEqual(clean_name("Greta's Kettle"), "Greta's Kettle")
        for bad in ("", "Ok", "Game 7", "one two three four five", "x" * 31, "<b>Frost</b>", None, 12, "Frost; DROP TABLE"):
            self.assertEqual(clean_name(bad), "", bad)


class KeepingTest(AlbumCase):
    def test_a_finished_game_is_counted_named_and_dated(self):
        out = self.album.keep(record("greta", "won"), "g-1")
        self.assertEqual((out["ok"], out["again"], out["moved"]), (True, False, 0))
        game = out["game"]
        self.assertEqual((game["id"], game["who"], game["result"], game["how"], game["date"], game["by"]), (1, "greta", "won", "mate", "2026-12-22", "pond"))
        self.assertEqual(game["name"], GAME_NAMES[0])
        self.assertEqual(len(game["moves"]), 40)
        self.assertEqual(self.album.all()["tally"]["greta"], {"games": 1, "you": 1, "them": 0, "draws": 0, "run": 1, "level": 0})
        self.assertEqual(self.album.all()["tally"]["nils"]["games"], 0)

    def test_one_game_is_never_kept_twice(self):
        self.album.keep(record(), "same")
        again = self.album.keep(record(), "same")
        self.assertEqual((again["ok"], again["again"], again["game"]), (True, True, None))
        self.assertEqual(self.album.all()["tally"]["nils"]["games"], 1)
        self.assertEqual(len(self.album.all()["games"]), 1)

    def test_what_is_not_a_game_is_not_kept(self):
        self.assertFalse(self.album.keep({"who": "nils"}, "x")["ok"])
        self.assertFalse(self.album.keep(record(plies=4), "y")["ok"])
        self.assertEqual(self.album.all()["games"], [])

    def test_the_newest_game_comes_first_and_every_name_is_different(self):
        self.play(*["won", "lost", "draw"] * 15)
        games = self.album.all()["games"]
        self.assertEqual([g["id"] for g in games[:3]], [45, 44, 43])
        names = [g["name"] for g in games]
        self.assertEqual(len(set(names)), 45)
        self.assertIn(GAME_NAMES[0] + " II", names, "when the list runs out it starts again with a number")
        self.assertEqual(self.album.all()["tally"]["nils"], {"games": 45, "you": 15, "them": 15, "draws": 15, "run": 0, "level": 0})

    def test_it_is_all_still_there_next_time(self):
        self.play("won", "won", "lost")
        self.album.rename(2, "lantern hour two")
        again = Album(self.file)
        self.assertEqual(again.all(), self.album.all())
        self.assertEqual(again.keep(record(), "nils-0-0")["again"], True, "and it remembers which games it has already kept")
        self.assertEqual(again.keep(record(), "new")["game"]["id"], 4)

    def test_a_spoilt_file_does_not_stop_the_game(self):
        os.makedirs(os.path.dirname(self.file), exist_ok=True)
        for spoilt in ("{ not json", "[1, 2, 3]", json.dumps({"games": [{"id": 1, "who": "nils"}, "x", {**record(), "id": "7"}],
                                                               "tally": {"nils": {"games": -4, "level": 99, "run": "up"}}})):
            with open(self.file, "w", encoding="utf-8") as f:
                f.write(spoilt)
            album = Album(self.file)
            self.assertEqual(album.all()["games"], [], spoilt)
            self.assertEqual(album.all()["tally"]["nils"], {"games": 0, "you": 0, "them": 0, "draws": 0, "run": 0, "level": 0})
        self.assertTrue(Album(self.file).keep(record(), "after")["ok"])


class LevelTest(AlbumCase):
    def test_two_wins_running_make_them_sharper_and_two_losses_gentler(self):
        self.assertEqual(self.play("won", "won"), [0, 1])
        self.assertEqual(self.album.level("nils"), 1)
        self.assertEqual(self.play("won"), [0], "the count starts again after a move")
        self.assertEqual(self.play("lost", "lost"), [0, -1])
        self.assertEqual(self.album.level("nils"), 0)
        self.assertEqual(self.play("lost", "lost", "lost", "lost"), [0, -1, 0, -1])
        self.assertEqual(self.album.level("nils"), -2)

    def test_a_win_and_a_loss_turn_about_change_nothing_and_a_draw_starts_the_count_again(self):
        self.assertEqual(self.play("won", "lost", "won", "lost", "won"), [0, 0, 0, 0, 0])
        self.assertEqual(self.play("draw", "won", "draw", "won"), [0, 0, 0, 0])
        self.assertEqual(self.album.level("nils"), 0)

    def test_the_level_stops_at_either_end(self):
        self.assertEqual(self.play(*["lost"] * 8), [0, -1, 0, -1, 0, 0, 0, 0])
        self.assertEqual(self.album.level("nils"), -2)
        self.assertEqual(self.play(*["won"] * 10), [0, 1, 0, 1, 0, 1, 0, 1, 0, 0])
        self.assertEqual(self.album.level("nils"), 2)

    def test_each_opponent_has_a_level_of_their_own(self):
        self.play("lost", "lost", who="greta")
        self.play("won", "won", who="nils")
        self.assertEqual([self.album.level(who) for who in ("nils", "greta", "ferryman")], [1, -1, 0])

    def test_a_pinned_level_stays_where_it_is(self):
        self.assertEqual(self.play("lost", "lost", "lost", pinned=True), [0, 0, 0])
        self.assertEqual(self.album.level("nils"), 0)
        self.assertEqual(self.album.all()["tally"]["nils"]["them"], 3, "the score is still kept")

    def test_the_player_can_put_the_level_where_they_like(self):
        self.play("won")
        self.assertTrue(self.album.set_level("nils", -2))
        self.assertEqual((self.album.level("nils"), self.album.all()["tally"]["nils"]["run"]), (-2, 0))
        self.assertEqual(self.play("won"), [0], "the earlier win no longer counts towards a move")
        for who, level in (("nils", 3), ("nils", "1"), ("nils", True), ("stranger", 0), (None, None)):
            self.assertFalse(self.album.set_level(who, level))
        self.assertEqual(Album(self.file).level("nils"), -2)


class NamingTest(AlbumCase):
    def test_a_model_may_name_a_game_once_the_name_is_usable_and_free(self):
        self.play("won", "lost")
        named = self.album.rename(1, "borrowed mittens")
        self.assertEqual((named["name"], named["by"]), ("Borrowed Mittens", "model"))
        taken = self.album.rename(2, "Borrowed MITTENS")
        self.assertEqual((taken["name"], taken["by"]), (GAME_NAMES[1], "pond"), "no two games share a name")
        self.assertEqual(self.album.rename(2, "Game 2")["by"], "pond")
        self.assertEqual(self.album.rename(99, "Thaw"), {})
        self.assertEqual(self.album.find(1)["name"], "Borrowed Mittens")
        self.assertEqual(self.album.find("1"), {})
        self.assertEqual(self.album.names(), ["Borrowed Mittens", GAME_NAMES[1]])

    def test_the_score_as_the_opponent_would_think_it(self):
        self.assertEqual(self.album.score_sentence("nils"), "We have not finished a game together before.")
        self.assertEqual(self.album.lead("nils"), "even")
        self.play("won")
        self.assertEqual(self.album.score_sentence("nils"), "Of the 1 game we have finished, I have won 0 and you have won 1.")
        self.assertEqual(self.album.lead("nils"), "you")
        self.play("lost", "lost", "draw")
        self.assertEqual(self.album.score_sentence("nils"), "Of the 4 games we have finished, I have won 2 and you have won 1.")
        self.assertEqual(self.album.lead("nils"), "me")
        self.assertEqual(self.album.lead("greta"), "even")


class ChoiceLogTest(unittest.TestCase):
    def test_every_choice_a_model_was_asked_for_is_counted(self):
        with tempfile.TemporaryDirectory() as folder:
            file = os.path.join(folder, "save", "choices.json")
            log = ChoiceLog(file)
            self.assertEqual(log.all(), {})
            log.add("bonsai-2:9b", True, True, False, 2300)
            log.add("bonsai-2:9b", True, False, False, 2500)
            log.add("bonsai-2:9b", False, False, True, 5000)
            log.add("bonsai-2:9b", False, True, False, 900)      # no move named: nothing to call the strongest
            log.add("gemma3:4b", True, False, False, 700)
            log.add("", True, True, False, 10)
            self.assertEqual(log.all(), {"bonsai-2:9b": {"asked": 4, "chose": 2, "strongest": 1, "late": 1, "ms": 4800},
                                         "gemma3:4b": {"asked": 1, "chose": 1, "strongest": 0, "late": 0, "ms": 700}})
            self.assertEqual(ChoiceLog(file).all(), log.all())
            with open(file, "w", encoding="utf-8") as f:
                f.write("spoilt")
            self.assertEqual(ChoiceLog(file).all(), {})


if __name__ == "__main__":
    unittest.main()
