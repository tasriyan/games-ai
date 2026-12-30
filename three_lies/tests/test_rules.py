"""The rules of a night, and that every night can be worked out, whoever the keeper blames."""
import itertools
import random
import unittest

from three_lies.house.nights import GUESTS, NIGHTS, SIGNS, place, places
from three_lies.house.rules import (QUESTION, TIDE, WRONG_PROOF, Night, NotNow, fair, in_common, left, offer, provable, speaks_against, suspects)

EVERY = [(n, b) for n in NIGHTS for b in suspects(n)]


class TheGuests(unittest.TestCase):
    def test_any_two_guests_have_exactly_one_thing_in_common(self):
        for a, b in itertools.combinations(GUESTS, 2):
            self.assertEqual(len(in_common(a, b)), 1, (a, b))

    def test_any_two_facts_belong_to_exactly_one_guest(self):
        for s, t in itertools.combinations(SIGNS, 2):
            for v, w in itertools.product(SIGNS[s]["values"], SIGNS[t]["values"]):
                self.assertEqual(len([g for g in GUESTS.values() if g[s] == v and g[t] == w]), 1, (s, v, t, w))

    def test_so_exactly_three_of_his_four_answers_are_lies(self):
        for n, b in EVERY:
            night = Night(n, b)
            self.assertEqual(sum(night.story(s) != night.truth(s) for s in SIGNS), 3, (n, b))


class TheEvidence(unittest.TestCase):
    def test_nothing_in_the_room_speaks_against_the_guest(self):
        for n, facts in NIGHTS.items():
            for piece in facts["evidence"]:
                self.assertFalse(speaks_against(piece, GUESTS[facts["guest"]][piece["sign"]]), (n, piece["short"]))

    def test_every_night_has_one_thing_that_says_what_is_and_three_that_say_what_is_not(self):
        for n, facts in NIGHTS.items():
            self.assertEqual({p["sign"] for p in facts["evidence"]}, set(SIGNS), n)
            self.assertEqual([len([p for p in facts["evidence"] if k in p]) for k in ("is", "not")], [1, 3], n)

    def test_the_room_alone_never_gives_it_away(self):
        for n, facts in NIGHTS.items():
            self.assertEqual(len(left(facts["evidence"])), 2, n)

    def test_everything_that_proves_something_is_there_to_be_shown(self):
        for n, facts in NIGHTS.items():
            for piece in facts["evidence"]:
                self.assertTrue(piece["where"])
                for thing, because in piece["where"].items():
                    self.assertIn(thing, places(n), (n, thing))
                    self.assertGreater(len(because), 20)

    def test_every_thing_has_a_name_and_something_to_see(self):
        for n in NIGHTS:
            for k, p in places(n).items():
                self.assertTrue(p["name"], (n, k))
                self.assertTrue(p["see"], (n, k))
                self.assertIn(1 if isinstance(p["see"], str) else len(p["see"]), (1, 2), (n, k))
                if p.get("near"):
                    self.assertTrue(p["alt"], (n, k))
        self.assertNotIn("basin", places(3))
        self.assertEqual(place(1, "lamp")["see"], "An ordinary lamp.")

    def test_no_text_in_the_room_names_the_guest_or_draws_the_conclusion(self):
        for n, facts in NIGHTS.items():
            texts = [facts["room"], *facts["outside"]["text"], facts["outside"]["alt"], facts["flood"], facts["lost"]["alt"], facts["lost"]["text"]]
            for p in places(n).values():
                texts += [p["name"], p.get("alt", ""), *(p["see"] if isinstance(p["see"], list) else [p["see"]])]
            for text in texts:
                for word in (GUESTS[facts["guest"]]["name"], GUESTS[facts["guest"]]["light"], "rainbow", "northern", "aurora"):
                    self.assertNotIn(word.lower(), text.lower(), (n, text))


class WhomHeBlames(unittest.TestCase):
    def test_whoever_understands_everything_is_certain_in_the_end(self):
        for n, b in EVERY:
            self.assertTrue(fair(n, b))
            night = Night(n, b)
            seen = NIGHTS[n]["evidence"]
            for s in provable(n, b):
                night.ask(s)
                night.show(s, night.proofs(s)[0])
            self.assertLessEqual(night.tide, 3)
            self.assertEqual(left(seen, night.said, night.right), [night.guest], (n, b))

    def test_even_somebody_who_asks_everything_and_errs_once_has_time_left(self):
        for n, b in EVERY:
            night = Night(n, b)
            for s in SIGNS:
                night.ask(s)
            self.assertIsNone(night.show("hour", "lamp"))
            self.assertLess(night.tide, TIDE)

    def test_he_never_blames_his_guest_or_somebody_who_can_be_seen_outside(self):
        for n, b in EVERY:
            self.assertNotEqual(b, NIGHTS[n]["guest"])
            self.assertNotIn(b, NIGHTS[n]["shown"])
        self.assertNotIn("mona", suspects(2), "the moon is in the window")

    def test_there_are_always_three_to_choose_from_whoever_has_been_let_out(self):
        guests = [f["guest"] for f in NIGHTS.values()]
        self.assertEqual(len(set(guests)), len(NIGHTS))
        for n in NIGHTS:
            for k in range(len(guests) + 1):
                for gone in itertools.combinations(guests, k):
                    three = offer(n, gone, random.Random(k))
                    self.assertEqual(len({g for g, _ in three}), 3)
                    self.assertFalse({g for g, _ in three} & set(gone))
                    self.assertTrue(all(c == len(provable(n, g)) and c >= 2 for g, c in three))

    def test_the_offer_holds_somebody_it_would_be_foolish_to_blame(self):
        for n in NIGHTS:
            counts = {c for seed in range(40) for _, c in offer(n, (), random.Random(seed))}
            self.assertEqual(counts, {2, 3}, n)
            self.assertTrue(all(3 in [c for _, c in offer(n, (), random.Random(seed))] for seed in range(40)))


class ANight(unittest.TestCase):
    def setUp(self):
        self.night = Night(1, "vesper")          # four blue milk fire, against four red honey window

    def test_a_question_costs_a_step_and_can_be_asked_once(self):
        self.assertEqual(self.night.ask("coat"), "blue")
        self.assertEqual(self.night.tide, QUESTION)
        with self.assertRaises(NotNow):
            self.night.ask("coat")
        with self.assertRaises(NotNow):
            self.night.ask("name")
        self.assertEqual(self.night.tide, QUESTION)

    def test_the_right_thing_gets_the_truth_for_nothing(self):
        self.night.ask("coat")
        found = self.night.show("coat", "coats")
        self.assertIn("red", found["where"]["coats"])
        self.assertEqual((self.night.right, self.night.tide, self.night.failed), ({"coat": "red"}, 1, 0))
        with self.assertRaises(NotNow):
            self.night.show("coat", "coats")

    def test_the_wrong_thing_costs_two_steps_and_can_be_tried_again(self):
        self.night.ask("coat")
        self.assertIsNone(self.night.show("coat", "cat"))
        self.assertEqual((self.night.tide, self.night.failed, self.night.vain), (1 + WRONG_PROOF, 1, ["coat"]))
        self.assertTrue(self.night.show("coat", "basin"))
        self.assertEqual(self.night.tide, 3)

    def test_the_truth_cannot_be_proved_wrong(self):
        self.assertEqual(self.night.ask("hour"), "four")
        for thing in places(1):
            self.assertIsNone(self.night.proof("hour", thing))

    def test_nothing_can_be_proved_before_he_has_said_it_and_nothing_with_what_is_not_there(self):
        with self.assertRaises(NotNow):
            self.night.show("coat", "coats")
        self.night.ask("coat")
        with self.assertRaises(NotNow):
            self.night.show("coat", "piano")
        self.assertEqual(self.night.tide, 1)

    def test_when_the_floor_is_wet_he_stops_but_the_door_does_not(self):
        self.night.ask("coat")
        for _ in range(4):
            if not self.night.flooded:
                self.night.show("coat", "cat")
        self.assertEqual(self.night.tide, TIDE)
        self.assertTrue(self.night.flooded)
        for act in (lambda: self.night.ask("tea"), lambda: self.night.show("coat", "coats")):
            with self.assertRaises(NotNow):
                act()
        self.assertTrue(self.night.put_in("iris"))
        self.assertTrue(self.night.won)

    def test_the_door_takes_one_card(self):
        self.assertFalse(self.night.put_in("bolt"))
        self.assertTrue(self.night.over and not self.night.won)
        for act in (lambda: self.night.put_in("iris"), lambda: self.night.ask("tea"), lambda: self.night.show("coat", "coats")):
            with self.assertRaises(NotNow):
                act()

    def test_it_can_be_kept_and_gone_on_with(self):
        self.night.ask("coat"), self.night.ask("tea"), self.night.show("tea", "cat"), self.night.show("coat", "basin")
        again = Night.unpack(self.night.pack())
        self.assertEqual(again.pack(), self.night.pack())
        self.assertEqual(again.ask("seat"), "fire")

    def test_a_kept_night_that_does_not_hold_together_is_refused(self):
        self.night.ask("coat"), self.night.show("coat", "coats")
        good = self.night.pack()
        for change in ({"tide": 0}, {"tide": 1.0 if False else 7}, {"said": {"coat": "red"}}, {"right": {"coat": "blue"}}, {"right": {"tea": "honey"}}, {"blame": "iris"}, {"blame": "nobody"}, {"number": 9}, {"card": "joker"},
                       {"failed": -1}, {"failed": True}, {"vain": ["seat"]}, {"said": None}, {"said": [1]}):
            with self.assertRaises(ValueError, msg=change):
                Night.unpack({**good, **change})
        for bad in (None, [], "night", {}, {k: v for k, v in good.items() if k != "tide"}):
            with self.assertRaises(ValueError):
                Night.unpack(bad)


class WhoPlays(unittest.TestCase):
    """Four kinds of visitors, so that a change to the rules or to a night shows in how they fare."""

    def share(self, play):
        return sum(play(n, b) for n, b in EVERY) / len(EVERY)

    def test_believing_him_never_works(self):
        def believes(n, b):
            told = {s: Night(n, b).story(s) for s in SIGNS}
            return next(g for g, f in GUESTS.items() if all(f[s] == v for s, v in told.items())) == NIGHTS[n]["guest"]
        self.assertEqual(self.share(believes), 0)

    def test_looking_without_asking_gets_half_way(self):
        self.assertEqual(self.share(lambda n, b: 1 / len(left(NIGHTS[n]["evidence"]))), .5)

    def test_looking_asking_and_showing_always_works(self):
        def careful(n, b):
            night, seen = Night(n, b), NIGHTS[n]["evidence"]
            for s in SIGNS:
                if len(left(seen, night.said, night.right)) == 1:
                    break
                said = night.ask(s)
                thing = next((t for p in seen if p["sign"] == s and speaks_against(p, said) for t in p["where"]), "")
                if thing:
                    night.show(s, thing)
            return left(seen, night.said, night.right) == [night.guest] and not night.flooded
        self.assertEqual(self.share(careful), 1)


if __name__ == "__main__":
    unittest.main()
