"""A whole visit, from the sand to the last page: what the visitor may do, what the page is told, and what the book remembers."""
import datetime
import json
import os
import random
import tempfile
import unittest

from three_lies.house import lines
from three_lies.house.book import Book, clean_entry
from three_lies.house.keeper import Keeper
from three_lies.house.nights import GUESTS, NIGHTS, SIGNS, places
from three_lies.house.rules import NotNow, suspects
from three_lies.house.visit import Visit
from three_lies.tests.fakes import FakeOllama, Prefs, wait_for

class VisitCase(unittest.TestCase):
    model = False

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.file = os.path.join(self.dir.name, "save", "visits.json")
        self.fake = FakeOllama(down=not self.model)
        self.visit = self.come()

    def come(self, seed=1):
        """The game is started, with whatever the book says."""
        self.keeper = Keeper(Prefs(model=self.model), lambda *a: None, self.fake, deadline=1.0, rng=random.Random(seed))
        self.addCleanup(self.keeper.close)
        if self.model:
            self.keeper.start()
            wait_for(lambda: self.keeper.public()["status"] == "ready")
        self.book = Book(self.file, today=lambda: datetime.date(2026, 12, 27))
        return Visit(self.book, self.keeper, rng=random.Random(seed))

    def go_in(self, number=1, blame=""):
        """Into the room, with the keeper pointing at whoever the test wants."""
        self.visit.arrive(number)
        if blame:
            self.keeper.whom_he_blames = lambda: (blame, "rules")
        self.visit.enter()
        return self.visit.night

    def play(self, number, won=True, blame=""):
        self.go_in(number, blame)
        self.visit.put_in(NIGHTS[number]["guest"] if won else self.visit.night.blame)
        if won:
            self.visit.let_out()
        self.visit.leave()


class TheVisit(VisitCase):
    def test_the_title_page_offers_the_first_night_only(self):
        page = self.visit.public()
        self.assertEqual((page["at"], page["night"], page["outside"]), ("title", None, None))
        self.assertEqual([(n["number"], n["open"], n["going_on"], n["won"], n["lost"]) for n in page["nights"]], [(1, True, False, False, False), (2, False, False, False, False), (3, False, False, False, False)])
        for number in (2, 3, 0, 4, "1", True, None, 1.0):
            with self.assertRaises(NotNow, msg=number):
                self.visit.arrive(number)

    def test_outside_first_then_the_room_with_a_welcome(self):
        self.visit.arrive(1)
        page = self.visit.public()
        self.assertEqual((page["at"], page["outside"]["number"], page["night"]), ("outside", 1, None))
        self.visit.enter()
        page = self.visit.public()
        self.assertEqual((page["at"], page["night"]["tide"], page["say"]), ("room", 0, lines.GREET[1][0]))
        self.assertEqual(set(page["night"]["places"]), set(places(1)))
        with self.assertRaises(NotNow):
            self.visit.enter()

    def test_a_question_is_answered_as_the_other_one_would(self):
        night = self.go_in(1, "vesper")
        self.visit.ask("coat")
        page = self.visit.public()
        self.assertEqual((page["night"]["said"], page["night"]["tide"]), ({"coat": "blue"}, 1))
        self.assertIn(page["say"], lines.FIRST["coat"]["blue"])
        self.assertEqual(page["night"]["words"]["coat"], page["say"])
        self.assertIn("call it a lie", page["see"])
        self.visit.ask("coat")
        self.assertEqual(night.tide, 1, "the same question again costs nothing")
        self.assertIn("blue", self.visit.public()["say"].lower())

    def test_the_right_thing_makes_him_put_it_right(self):
        night = self.go_in(1, "vesper")
        self.visit.ask("coat")
        self.visit.doubt("coat")
        self.assertIn(self.visit.public()["say"], lines.DARE)
        self.assertEqual(night.tide, 1)
        self.visit.show("coat", "coats")
        page = self.visit.public()
        self.assertEqual((page["night"]["right"], page["night"]["tide"]), ({"coat": "red"}, 1))
        self.assertIn(page["say"], lines.RIGHT["coat"]["red"])
        self.assertIn("red", page["see"])
        with self.assertRaises(NotNow):
            self.visit.doubt("coat")
        self.visit.ask("coat")
        self.assertIn("red", self.visit.public()["say"].lower(), "asked again he repeats what he has put right")

    def test_the_wrong_thing_brings_the_sea_up_two_steps(self):
        self.go_in(1, "vesper")
        self.visit.ask("coat")
        self.visit.show("coat", "cat")
        page = self.visit.public()
        self.assertEqual((page["night"]["tide"], page["night"]["vain"]), (3, ["coat"]))
        self.assertIn(page["say"], lines.NO_PROOF)
        self.assertIn("two steps", page["see"])

    def test_nothing_is_said_about_what_was_not_asked(self):
        self.go_in(1, "vesper")
        for act in (lambda: self.visit.doubt("coat"), lambda: self.visit.show("coat", "coats"), lambda: self.visit.ask("name"), lambda: self.visit.ask(None), lambda: self.visit.look("piano"), lambda: self.visit.look(None),
                    lambda: self.visit.put_in("joker"), lambda: self.visit.put_in(None), lambda: self.visit.let_out(), lambda: self.visit.show_who()):
            with self.assertRaises(NotNow):
                act()
        self.assertEqual(self.visit.public()["night"]["tide"], 0)

    def test_he_grumbles_about_a_thing_once(self):
        self.go_in(1)
        self.visit.look("sill")
        self.assertEqual(self.visit.public()["say"], lines.TONIGHT[1]["sill"])
        self.visit.look("sill")
        self.assertEqual(self.visit.public()["say"], "")
        self.visit.look("cat")
        self.assertIn(self.visit.public()["say"], lines.ASIDES["cat"])
        self.assertEqual(self.visit.public()["night"]["notes"]["seen"], ["sill", "cat"] if list(places(1)).index("sill") < list(places(1)).index("cat") else ["cat", "sill"])

    def test_at_the_eighth_step_he_stops_answering(self):
        self.go_in(1, "vesper")
        self.visit.ask("coat")
        for _ in range(3):
            self.visit.show("coat", "cat")
        page = self.visit.public()
        self.assertEqual((page["night"]["tide"], page["night"]["flooded"]), (7, False))
        self.assertIn("One more step", page["see"])
        self.visit.ask("tea")
        page = self.visit.public()
        self.assertEqual((page["night"]["tide"], page["night"]["flooded"]), (8, True))
        self.assertIn("one card", page["see"])
        for act in (lambda: self.visit.ask("hour"), lambda: self.visit.doubt("coat"), lambda: self.visit.show("coat", "coats"), lambda: self.visit.tell("When did they come?")):
            with self.assertRaises(NotNow):
                act()
        self.visit.put_in("iris")
        self.assertEqual(self.visit.public()["at"], "open")

    def test_the_right_card_opens_the_door_and_the_next_night(self):
        self.go_in(1, "vesper")
        self.visit.ask("coat"), self.visit.show("coat", "coats")
        self.visit.put_in("iris")
        end = self.visit.public()["night"]["end"]
        self.assertEqual((end["guest"], end["title"], end["go"]), ("iris", NIGHTS[1]["open"]["title"], "Let her out"))
        self.visit.let_out()
        page = self.visit.public()
        self.assertEqual(page["at"], "home")
        end = page["night"]["end"]
        self.assertEqual([(x["said"], x["how"]) for x in end["lies"]], [("Blue", "You proved it."), ("Milk", "You never asked."), ("By the fire", "You never asked.")])
        self.assertEqual(end["lies"][1]["short"], "Nothing in the room gave that one away.")
        self.assertIn("Vesper", end["blamed"])
        self.assertIn("one question,", end["count"])
        self.assertFalse(end["last"])
        self.visit.leave()
        nights = self.visit.public()["nights"]
        self.assertEqual((nights[0]["won"], nights[0]["name_of"], nights[0]["tries"], nights[0]["proved"], nights[0]["provable"], nights[0]["tide"]), (True, "Iris", 1, 1, 2, 1))
        self.assertEqual([n["open"] for n in nights], [True, True, False])
        self.assertFalse(nights[0]["going_on"])

    def test_the_wrong_card_ends_the_night_without_telling(self):
        self.go_in(1, "vesper")
        self.visit.ask("hour"), self.visit.ask("coat")
        self.visit.put_in("vesper")
        page = self.visit.public()
        self.assertEqual((page["at"], page["night"]["end"]["won"]), ("lost", False))
        self.assertIn(page["say"], lines.BYE)
        self.assertIn("Vesper's card", page["night"]["end"]["wrong"])
        self.assertIn("He lied to you once. You never proved it.", page["night"]["end"]["count"])
        self.assertNotIn("Iris", json.dumps({k: v for k, v in page.items() if k != "guests"}))
        self.visit.show_who()
        page = self.visit.public()
        self.assertEqual((page["at"], page["night"]["end"]["title"]), ("shown", "It was Iris, the rainbow"))
        self.visit.leave()
        nights = self.visit.public()["nights"]
        self.assertEqual((nights[0]["won"], nights[0]["lost"], nights[1]["open"]), (False, True, True))
        self.assertNotIn("name_of", nights[0])

    def test_the_page_is_never_told_the_secret_before_the_card_is_in(self):
        for n in NIGHTS:
            if n > 1:
                self.play(n - 1, won=False)
            for blame in suspects(n):
                night = self.go_in(n, blame)
                for act in (lambda: self.visit.look("clock"), lambda: self.visit.ask("hour"), lambda: self.visit.doubt("hour"), lambda: self.visit.show("hour", "clock"), lambda: self.visit.ask("tea")):
                    act()
                    page = self.visit.public()
                    text = json.dumps({k: v for k, v in page.items() if k != "guests"})
                    for g in (night.guest, night.blame):
                        self.assertNotIn(GUESTS[g]["name"], text.replace("Will you", "").replace("Will be", ""), (n, blame))
                        self.assertNotIn(f'"{g}"', text)
                    self.assertNotIn("evidence", text)
                    self.assertNotIn('"short"', text)
                    self.assertNotIn("end", page["night"])
                self.visit.again_from_the_start()
                self.visit.leave()
                self.book.going_on.clear()

    def test_the_same_night_again_starts_dry_and_may_blame_somebody_else(self):
        self.go_in(1, "vesper")
        self.visit.ask("coat")
        self.keeper.whom_he_blames = lambda: ("will", "rules")
        self.visit.again_from_the_start()
        page = self.visit.public()
        self.assertEqual((page["at"], page["night"]["tide"], page["night"]["said"]), ("room", 0, {}))
        self.assertIn(page["say"], lines.GREET_AGAIN)
        self.assertEqual(self.visit.night.blame, "will")

    def test_somebody_who_has_been_let_out_is_not_blamed_again(self):
        offered = []
        original = self.keeper.think_it_over
        self.keeper.think_it_over = lambda guest, three: (offered.append({g for g, _ in three}), original(guest, three))
        self.play(1), self.play(2)
        for seed in range(30):
            self.visit._rng = random.Random(seed)
            self.visit.arrive(3), self.visit.leave()
        self.assertTrue(all(not o & {"iris", "aurora"} for o in offered[2:]))
        self.assertEqual(self.book.gone(), ["iris", "aurora"])


class Typing(VisitCase):
    """Without a model the words alone decide, and only when they can mean one thing."""

    def test_a_clear_question_is_asked(self):
        self.go_in(1, "vesper")
        self.assertEqual(self.visit.tell("What colour is their coat, then?"), {"asked": "coat"})
        self.assertEqual(self.visit.public()["night"]["said"], {"coat": "blue"})

    def test_small_talk_and_guesses_cost_nothing(self):
        self.go_in(1, "vesper")
        for text, from_ in (("Lovely weather for it.", lines.SMALL), ("Let me up, please.", lines.SMALL), ("Is it Vesper?", lines.NAME), ("Who is up there?", lines.NAME), ("is it the moon", lines.NAME), ("You are a liar!", lines.NOTHING_YET)):
            self.assertIsNone(self.visit.tell(text), text)
            self.assertIn(self.visit.public()["say"], from_, text)
        self.assertEqual((self.visit.night.tide, self.visit.night.said), (0, {}))

    def test_an_unclear_question_is_asked_back(self):
        self.go_in(1, "vesper")
        self.assertEqual(self.visit.tell("Do you take milk?"), {"unsure": "tea"})
        self.assertIn("in their tea", self.visit.public()["say"])
        self.assertEqual(self.visit.night.tide, 0)

    def test_he_can_be_called_a_liar_in_words(self):
        self.go_in(1, "vesper")
        self.visit.ask("coat"), self.visit.ask("hour")
        self.assertEqual(self.visit.tell("You're lying about the coat"), {"doubt": "coat"})
        self.assertIn(self.visit.public()["say"], lines.DARE)
        self.assertIsNone(self.visit.tell("That's a lie."))
        self.assertIn(self.visit.public()["say"], lines.WHICH)
        self.visit.show("coat", "coats")
        self.assertEqual(self.visit.tell("That's a lie."), {"doubt": "hour"}, "only one answer is left that he could mean")

    def test_nothing_is_nothing(self):
        self.go_in(1)
        for text in ("", "   ", None):
            with self.assertRaises(NotNow):
                self.visit.tell(text)


class TheBook(VisitCase):
    def test_an_evening_goes_on_after_the_game_was_closed(self):
        self.go_in(1, "vesper")
        self.visit.look("sill"), self.visit.ask("coat"), self.visit.show("coat", "cat"), self.visit.show("coat", "coats"), self.visit.ask("tea")
        self.visit.note({"struck": {"coat": ["blue", "yellow"], "hour": ["noon"]}, "seen": ["sill", "coats", "piano"]})
        before = self.visit.public()["night"]
        self.visit = self.come(seed=2)
        page = self.visit.public()
        self.assertEqual((page["at"], page["nights"][0]["going_on"]), ("title", True))
        self.visit.arrive(1)
        page = self.visit.public()
        self.assertEqual(page["at"], "room")
        self.assertEqual(page["night"], before)
        self.assertEqual(page["night"]["notes"], {"struck": {"coat": ["blue", "yellow"]}, "seen": [t for t in places(1) if t in ("sill", "coats")]})
        self.assertEqual(self.visit.night.blame, "vesper")
        self.visit.look("sill")
        self.assertEqual(self.visit.public()["say"], "", "he has said that already")

    def test_leaving_an_evening_does_not_end_it(self):
        self.go_in(1, "vesper")
        self.visit.ask("tea")
        self.visit.leave()
        self.assertTrue(self.visit.public()["nights"][0]["going_on"])
        self.visit.arrive(1)
        self.assertEqual(self.visit.public()["night"]["said"], {"tea": "milk"})

    def test_two_evenings_can_wait_at_the_same_time(self):
        self.play(1)
        self.go_in(1, "will"), self.visit.ask("coat"), self.visit.leave()
        self.go_in(2, "will"), self.visit.ask("tea"), self.visit.leave()
        self.visit = self.come(seed=3)
        self.assertEqual([n["going_on"] for n in self.visit.public()["nights"]], [True, True, False])
        self.visit.arrive(1)
        self.assertEqual(self.visit.public()["night"]["said"], {"coat": "yellow"})

    def test_the_last_page_is_still_open_after_the_game_was_closed(self):
        self.go_in(1, "vesper")
        self.visit.put_in("iris")
        self.visit = self.come(seed=2)
        self.assertEqual(self.visit.public()["at"], "open")
        self.visit.let_out()
        self.assertEqual(self.visit.public()["at"], "home")
        self.visit.leave()
        self.visit = self.come(seed=2)
        self.assertEqual(self.visit.public()["at"], "title")

    def test_going_straight_on_to_the_next_night_closes_the_last_page(self):
        self.go_in(1)
        self.visit.put_in(NIGHTS[1]["guest"])
        self.visit.let_out()
        self.assertEqual(list(self.book.going_on), [1])
        self.visit.arrive(2)
        self.assertEqual(self.book.going_on, {2: self.book.going_on.get(2)} if 2 in self.book.going_on else {})
        self.visit = self.come()
        self.assertEqual(self.visit.public()["at"], "title")

    def test_coming_back_to_a_wet_floor_says_so(self):
        night = self.go_in(1, "vesper")
        self.visit.ask("coat")
        while not night.flooded:
            self.visit.show("coat", "lamp")
        self.visit.leave()
        self.visit.arrive(1)
        self.assertIn("one card", self.visit.public()["see"])

    def test_the_page_gets_a_copy(self):
        self.go_in(1, "vesper")
        page = self.visit.public()
        self.visit.ask("coat")
        self.visit.note({"struck": {"coat": ["blue"]}, "seen": ["cat"]})
        self.assertEqual((page["night"]["said"], page["night"]["words"], page["night"]["notes"]), ({}, {}, {"struck": {}, "seen": []}))

    def test_the_book_keeps_the_best_evening_and_counts_them_all(self):
        self.play(1, won=False)
        self.assertEqual((self.book.nights[1]["won"], self.book.nights[1]["tries"]), (False, 1))
        self.go_in(1, "vesper"), self.visit.ask("coat"), self.visit.ask("tea"), self.visit.put_in("iris"), self.visit.leave()
        self.assertEqual((self.book.nights[1]["won"], self.book.nights[1]["tries"], self.book.nights[1]["tide"]), (True, 2, 2))
        self.go_in(1, "vesper"), self.visit.ask("coat"), self.visit.put_in("iris"), self.visit.leave()
        self.assertEqual((self.book.nights[1]["tries"], self.book.nights[1]["tide"]), (3, 1))
        self.play(1, won=False)
        self.assertEqual((self.book.nights[1]["won"], self.book.nights[1]["tries"], self.book.nights[1]["tide"]), (True, 4, 1))
        self.assertEqual(self.book.nights[1]["date"], "2026-12-27")

    def test_whoever_was_told_is_remembered(self):
        self.play(1, won=False)
        self.assertEqual(self.book.gone(), [])
        self.go_in(1), self.visit.put_in(self.visit.night.blame), self.visit.show_who(), self.visit.leave()
        self.assertEqual(self.book.gone(), ["iris"])
        self.assertEqual(self.book.gone(besides=1), [])
        self.assertEqual(self.come().public()["nights"][0]["won"], False)

    def test_a_torn_book_loses_only_the_torn_pages(self):
        self.play(1)
        self.go_in(1, "vesper"), self.visit.ask("coat"), self.visit.leave()
        with open(self.file, encoding="utf-8") as f:
            good = json.load(f)
        for spoil in (lambda d: d["going_on"]["1"]["night"].update(tide=5), lambda d: d["going_on"].update({"1": "gone"}), lambda d: d["going_on"]["1"].pop("night"), lambda d: d.update(going_on=[]) or d.update(going_on={})):
            data = json.loads(json.dumps(good))
            spoil(data)
            with open(self.file, "w", encoding="utf-8") as f:
                json.dump(data, f)
            nights = self.come().public()["nights"]
            self.assertEqual((nights[0]["won"], nights[0]["going_on"]), (True, False))
        with open(self.file, "w", encoding="utf-8") as f:
            f.write("{ not json")
        self.assertEqual([n["open"] for n in self.come().public()["nights"]], [True, False, False])

    def test_entries_that_make_no_sense_are_left_out(self):
        good = {"won": True, "seen": True, "tries": 2, "asked": 3, "proved": 1, "provable": 2, "tide": 4, "date": "2026-12-27"}
        self.assertEqual(clean_entry(good), good)
        for change in ({"won": "yes"}, {"tries": 0}, {"tries": True}, {"asked": 5}, {"proved": 3}, {"tide": 9}, {"tide": None}):
            self.assertEqual(clean_entry({**good, **change}), {}, change)
        self.assertEqual(clean_entry(None), {})


class WithAModel(VisitCase):
    model = True

    def test_he_blames_whom_the_model_chose_and_says_what_it_wrote(self):
        self.visit.arrive(1)
        self.visit.enter()
        night = self.visit.night
        self.assertEqual(night.blame, self.keeper._offered[0][0], "the model said A")
        self.visit.ask("coat")
        self.assertIn(f"The model says {night.story('coat')}.", self.visit.public()["say"])

    def test_the_part_that_talks_is_never_told_the_secret(self):
        for n in NIGHTS:
            if n > 1:
                self.play(n - 1, won=False)
            self.fake.asked.clear()
            night = self.go_in(n)
            self.visit.tell("Nice weather."), self.visit.tell("When did they come?")
            self.assertTrue(wait_for(self.keeper.quiet))
            for job, messages in self.fake.asked:
                text = "\n".join(m for _, m in messages)
                if job == "blame":
                    continue
                for g in GUESTS.values():
                    self.assertNotIn(g["name"], text.replace("You will", ""), job)
                if job == "first":
                    self.assertNotIn("lie", text.lower().replace("belie", ""), "it is not told whether an answer is true")
                    self.assertFalse(any(night.truth(s) in text and night.truth(s) != night.story(s) and SIGNS[s]["ask"] in text for s in SIGNS), text)
                if job in ("aside", "chat", "read"):
                    self.assertNotIn("true answer", text)
            self.visit.leave()
            self.book.going_on.clear()

    def test_a_typed_question_needs_the_words_and_the_model_to_agree(self):
        self.go_in(1, "vesper")
        self.fake.replies["read"] = ['{"about": "B"}', '{"about": "E"}', '{"about": "A"}', '{"about": "D"}', '{"about": "C"}']
        self.assertEqual(self.visit.tell("What colour is the coat?"), {"asked": "coat"})
        self.assertEqual(self.visit.tell("Is the tea still warm?"), {"unsure": "tea"})
        self.assertEqual(self.visit.tell("Where did they put the cup?"), {"unsure": "tea"})
        self.assertIsNone(self.visit.tell("Good evening to you."), "the model hears a question, the words don't hold one")
        self.assertEqual(self.visit.tell("Where did they sit when they had their tea?"), {"asked": "tea"})
        self.assertEqual(self.visit.night.tide, 2)


if __name__ == "__main__":
    unittest.main()
