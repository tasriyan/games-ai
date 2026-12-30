"""The keeper and his model: what is asked beforehand, who waits for what, and what happens when nobody answers."""
import json
import random
import time
import unittest

from three_lies.house import lines
from three_lies.house.keeper import Keeper, letter, read_json
from three_lies.house.model import Ollama, pick_model
from three_lies.house.nights import SIGNS, places
from three_lies.house.rules import Night, offer
from three_lies.tests.fakes import Clock, FakeOllama, Prefs, wait_for


class KeeperCase(unittest.TestCase):
    def keeper(self, fake, ready=True, deadline=1.0, clock=time.monotonic, **prefs):
        self.sent = []
        k = Keeper(Prefs(**prefs), lambda e, d: self.sent.append((e, d["status"])), fake, deadline=deadline, clock=clock, rng=random.Random(5))
        self.addCleanup(k.close)
        k.start()
        if ready:
            self.assertTrue(wait_for(lambda: k.public()["status"] == "ready"), k.public())
        return k

    def night(self, number=1, blame="vesper"):
        return Night(number, blame)


class GettingReady(KeeperCase):
    def test_everything_is_asked_beforehand_one_thing_at_a_time(self):
        fake = FakeOllama()
        k = self.keeper(fake)
        night = self.night()
        k.get_ready(night)
        self.assertTrue(wait_for(k.quiet))
        self.assertEqual(fake.most_at_once, 1)
        self.assertEqual(fake.jobs("first"), ["first"] * 4)
        self.assertEqual(len(fake.jobs("right")), sum(len(night.proofs(s)) for s in SIGNS))
        self.assertEqual(len(fake.jobs("aside")), len(set(places(1)) - set(lines.TONIGHT[1])))
        self.assertEqual(fake.jobs()[:4], ["first"] * 4, "the answers come first")
        before = len(fake.asked)
        for s in SIGNS:
            line, by = k.answers(s, night.story(s))
            self.assertEqual(by, "model")
            self.assertIn(night.story(s), line)
        self.assertEqual(len(fake.asked), before, "nothing had to be asked again")

    def test_what_is_known_already_isnt_asked_again(self):
        fake = FakeOllama()
        k = self.keeper(fake)
        night = self.night()
        night.ask("coat"), night.show("coat", "coats"), night.ask("tea")
        k.get_ready(night, heard=["cat", "stove"])
        self.assertTrue(wait_for(k.quiet))
        self.assertEqual(len(fake.jobs("first")), 2)
        self.assertEqual(len(fake.jobs("right")), sum(len(night.proofs(s)) for s in SIGNS if s != "coat"))
        self.assertEqual(len(fake.jobs("aside")), len(set(places(1)) - set(lines.TONIGHT[1]) - {"cat", "stove"}))

    def test_what_the_visitor_waits_for_jumps_the_queue(self):
        fake = FakeOllama(delay=.03)
        k = self.keeper(fake)
        k.get_ready(self.night())
        line, by = k.chats("Nice evening.")
        self.assertEqual(by, "model", line)
        self.assertLessEqual(fake.jobs().index("chat"), 2)

    def test_a_line_that_is_already_being_asked_for_stays_in_front_when_it_has_to_be_asked_again(self):
        bad = [json.dumps({"answer": "I had rather not say.", "remark": ""})]
        fake = FakeOllama(delay=.05, right=bad)                 # only the very first of these replies is no good
        k = self.keeper(fake)
        night = self.night()
        for s in SIGNS:
            night.said[s] = night.story(s)                      # everything has been asked: what is prepared now is only for proofs
        k.get_ready(night)
        self.assertTrue(wait_for(lambda: fake.jobs("right")))
        k._add(("first", "hour"), 1.0, "You will be told what your answer is", "The key word is four.\n", k._answer("hour", "four"), 90)
        sign, thing = next((s, t) for s in SIGNS for t in sorted(night.proofs(s)))
        self.assertEqual(k.puts_right(sign, night.truth(sign), thing)[1], "model")
        self.assertEqual(fake.jobs()[:2], ["right", "right"])

    def test_a_new_night_drops_what_was_meant_for_the_old_one(self):
        fake = FakeOllama(delay=.02)
        k = self.keeper(fake)
        k.get_ready(self.night())
        k.think_it_over("aurora", [("will", 3), ("vesper", 2), ("bolt", 2)])
        self.assertEqual(k.whom_he_blames(), ("will", "model"))
        self.assertTrue(wait_for(k.quiet))
        self.assertLess(len(fake.asked), 5)


class HowHeBegins(KeeperCase):
    """Left to itself a small model starts every line the same way, so the keeper deals out the first words."""

    def firsts(self, fake, job, mark):
        return [m[-1][1].split(mark)[1].split("\n")[0] for j, m in fake.asked if j == job]

    def test_no_two_lines_of_an_evening_begin_the_same(self):
        fake = FakeOllama()
        k = self.keeper(fake)
        k.get_ready(self.night())
        self.assertTrue(wait_for(k.quiet))
        grumbles = self.firsts(fake, "aside", "Your line begins with: ")
        self.assertGreater(len(grumbles), 10)
        self.assertEqual(len(set(grumbles)), len(grumbles))
        remarks = self.firsts(fake, "first", "The remark begins with: ")
        self.assertEqual(len(set(remarks)), 4)

    def test_the_key_word_is_put_into_the_beginning(self):
        fake = FakeOllama()
        k = self.keeper(fake)
        for _ in range(3):
            k.get_ready(self.night())
            self.assertTrue(wait_for(k.quiet))
        asked = [m[-1][1] for j, m in fake.asked if j in ("first", "right")]
        self.assertFalse([t for t in asked if "{" in t])
        self.assertEqual({t for t in self.firsts(fake, "first", "The answer begins with: ") if t.startswith("It ")}, {"It was four", "It is blue"})

    def test_asked_again_he_begins_another_way(self):
        fake = FakeOllama(first=lambda m: json.dumps({"answer": "I had rather not say.", "remark": ""}))
        k = self.keeper(fake)
        k.get_ready(self.night())
        self.assertEqual(k.answers("tea", "milk")[1], "written")
        asked = [t for t in (m[-1][1] for j, m in fake.asked if j == "first") if "in their tea" in t]
        self.assertEqual((len(asked), len(set(asked))), (2, 2))

    def test_a_habit_is_no_line(self):
        fake = FakeOllama(first=lambda m: json.dumps({"answer": "My guest came at four.", "remark": "I would not have opened the door."}))
        k = self.keeper(fake)
        k._add(("first", "hour"), 1, "You will be told what your answer is", "", k._answer("hour", "four"), 90)
        self.assertEqual(k.answers("hour", "four")[1], "model")
        k._add(("first", "hour"), 1, "You will be told what your answer is", "", k._answer("hour", "four"), 90)
        self.assertEqual(k.answers("hour", "four")[1], "written", "the model has had that idea before")

    def test_not_everything_is_dusty(self):
        said = iter(["My, what a dusty lamp.", "Do mind that dusty clock.", "Oh, not the dusty plate."] + ["Dusty again."] * 20)
        k = self.keeper(FakeOllama(aside=lambda m: json.dumps({"say": next(said)})))
        for thing, by in (("lamp", "model"), ("clock", "model"), ("plate", "written")):
            k._prepare_aside(thing)
            self.assertTrue(wait_for(k.quiet))
            self.assertEqual(k.grumbles(1, thing)[1], by, thing)

    def test_a_thing_can_be_called_by_its_name(self):
        for thing, line, by in (("stove", "Careful with my stove.", "model"), ("cat", "Careful with my stove.", "written"), ("clock", "I hope it isn't broken.", "written"), ("clock", "Leave it. It's not working.", "written"), ("door", "The key is in the third drawer.", "written"), ("door", "Do knock before you lean on it.", "model")):
            k = self.keeper(FakeOllama(aside=lambda m, t=line: json.dumps({"say": t})))
            k._prepare_aside(thing)
            self.assertTrue(wait_for(k.quiet))
            self.assertEqual(k.grumbles(1, thing)[1], by, thing)


class WhomToBlame(KeeperCase):
    three = [("aurora", 3), ("vesper", 2), ("mona", 2)]

    def test_the_model_picks_by_letter(self):
        fake = FakeOllama(blame=['{"blame": "C"}'])
        k = self.keeper(fake)
        k.think_it_over("iris", self.three)
        self.assertEqual(k.whom_he_blames(), ("mona", "model"))
        asked = fake.asked[0][1][1][1]
        self.assertIn("Your guest is Iris.", asked)
        self.assertIn("A. Aurora: three things would give you away\nB. Vesper: two things", asked)

    def test_a_letter_that_isnt_there_is_asked_for_again_and_then_the_rules_choose(self):
        fake = FakeOllama(blame=['{"blame": "D"}', "Vesper, I think"])
        k = self.keeper(fake)
        k.think_it_over("iris", self.three)
        chosen, by = k.whom_he_blames()
        self.assertEqual((by, len(fake.jobs("blame"))), ("rules", 2))
        self.assertIn(chosen, ("vesper", "mona"), "one of those the least speaks against")

    def test_without_a_model_nobody_waits(self):
        for fake, prefs in ((FakeOllama(down=True), {}), (FakeOllama(models=[]), {}), (FakeOllama(), {"model": False})):
            k = self.keeper(fake, ready=False, deadline=5.0, **prefs)
            wait_for(lambda: k.public()["status"] in ("unreachable", "none", "off"))
            started = time.monotonic()
            k.think_it_over("iris", offer(1))
            self.assertEqual(k.whom_he_blames()[1], "rules")
            night = self.night()
            k.get_ready(night)
            self.assertEqual(k.answers("coat", "blue")[1], "written")
            self.assertEqual(k.puts_right("coat", "red", "coats")[1], "written")
            self.assertEqual(k.chats("Hello?")[1], "written")
            self.assertEqual(k.hears("When did they come?"), "?")
            self.assertLess(time.monotonic() - started, .5)
            self.assertEqual(fake.asked, [])


class WhatIsntUsed(KeeperCase):
    def test_a_line_with_a_fault_is_asked_for_once_more(self):
        fake = FakeOllama(first=[json.dumps({"answer": "My guest came at six.", "remark": "There."}), json.dumps({"answer": "My guest came at four.", "remark": "I had just swept."})])
        k = self.keeper(fake)
        k._add(("first", "hour"), 1, "You will be told what your answer is", "", k._answer("hour", "four"), 90)
        self.assertEqual(k.answers("hour", "four"), ("My guest came at four. I had just swept.", "model"))

    def test_two_faults_and_the_written_line_is_said(self):
        fake = FakeOllama(first=lambda m: json.dumps({"answer": "It was Iris, at four.", "remark": "There."}))
        k = self.keeper(fake)
        k.get_ready(self.night())
        line, by = k.answers("hour", "four")
        self.assertEqual(by, "written")
        self.assertIn(line, lines.FIRST["hour"]["four"])

    def test_nonsense_is_nothing(self):
        for text in ("", "not json", "[1, 2]", "null", '{"answer": 5}', '{"answer": ["a"], "remark": {}}'):
            k = self.keeper(FakeOllama(first=lambda m, t=text: t))
            k.get_ready(self.night())
            self.assertEqual(k.answers("coat", "blue")[1], "written", text)

    def test_a_reply_wrapped_in_talk_is_still_read(self):
        self.assertEqual(read_json('Of course! {"say": "No."} There you are.'), {"say": "No."})
        self.assertEqual(read_json(None), {})
        self.assertEqual((letter("b) ", "ABC"), letter("E", "ABC"), letter(2, "ABC"), letter("", "ABC")), ("B", "", "", ""))


class WhatWasWrittenForHim(KeeperCase):
    def test_he_goes_through_all_of_it_before_he_says_a_thing_again(self):
        k = self.keeper(FakeOllama())
        said = [k.written(lines.DARE) for _ in range(2 * len(lines.DARE))]
        self.assertEqual(said, lines.DARE * 2)

    def test_also_when_it_is_about_something_else(self):
        k = self.keeper(FakeOllama())
        about = list(lines.ABOUT.values())
        said = [k.written(lines.UNSURE, about=a) for a in about]
        self.assertEqual(said, [lines.UNSURE[i % len(lines.UNSURE)].format(about=a) for i, a in enumerate(about)])
        self.assertEqual(k.written(lines.AGAIN, word="five", Word="Five"), "As I said: five.")
        self.assertEqual(k.written(lines.AGAIN, word="blue", Word="Blue"), "I have told you that. Blue.")


class WhenItIsSlow(KeeperCase):
    def test_nobody_waits_longer_than_the_deadline(self):
        k = self.keeper(FakeOllama(delay=.6), deadline=.15)
        k.get_ready(self.night())
        started = time.monotonic()
        line, by = k.answers("coat", "blue")
        self.assertEqual(by, "written")
        self.assertLess(time.monotonic() - started, .4)
        self.assertIn(line, lines.FIRST["coat"]["blue"])

    def test_grumbling_never_waits(self):
        k = self.keeper(FakeOllama(delay=.3))
        k.get_ready(self.night())
        started = time.monotonic()
        self.assertEqual(k.grumbles(1, "cat")[1], "written")
        self.assertLess(time.monotonic() - started, .1)
        self.assertEqual(k.grumbles(1, "sill"), (lines.TONIGHT[1]["sill"], "written"))

    def test_what_comes_too_late_isnt_asked_for_again(self):
        fake = FakeOllama(delay=.15, first=[json.dumps({"answer": "I had rather not say.", "remark": ""})])
        k = self.keeper(fake, deadline=.05)
        night = self.night()
        k.get_ready(night)
        self.assertTrue(wait_for(lambda: fake.jobs("first")))
        self.assertEqual(k.answers("hour", night.story("hour"))[1], "written")
        self.assertEqual(k.grumbles(1, "clock")[1], "written")
        self.assertTrue(wait_for(k.quiet, 8))
        about = [m[-1][1] for _, m in fake.asked]
        self.assertEqual(sum(SIGNS["hour"]["ask"] in a and "Your answer" in a for a in about), 1, "the first reply was no good, and nobody was waiting for a second")
        self.assertFalse([a for a in about if "touched the clock" in a], "he has grumbled about the clock already")

    def test_a_model_that_breaks_is_left_alone_and_tried_again_later(self):
        fake, clock = FakeOllama(broken=True), Clock()
        k = self.keeper(fake, clock=clock)
        k.get_ready(self.night())
        self.assertTrue(wait_for(lambda: k.public()["status"] == "unreachable"))
        self.assertEqual(k.answers("coat", "blue")[1], "written")
        asked = len(fake.asked)
        time.sleep(.05)
        self.assertEqual(len(fake.asked), asked)
        fake.broken = False
        clock.now += 30
        self.assertTrue(wait_for(lambda: k.public()["status"] == "ready"))
        self.assertEqual(k.answers("tea", "milk")[1], "model")
        self.assertIn(("keeper", "unreachable"), self.sent)


class TheModel(KeeperCase):
    def test_which_one_is_taken(self):
        self.assertEqual(pick_model(["gemma3:4b", "bonsai-2:9b", "qwen3:8b"]), "qwen3:8b")
        self.assertEqual(pick_model(["gemma3:4b", "bonsai-2:9b"]), "bonsai-2:9b")
        self.assertEqual(pick_model(["llama3.2:latest"]), "llama3.2:latest")
        self.assertEqual(pick_model(["gemma3:4b", "qwen3:8b"], "gemma3:4b"), "gemma3:4b")
        self.assertEqual(pick_model(["llama3.2:latest", "qwen3:8b"], "llama3.2"), "llama3.2:latest")
        self.assertEqual(pick_model([]), "")

    def test_it_can_be_changed_and_turned_off(self):
        fake = FakeOllama()
        k = self.keeper(fake)
        self.assertEqual((k.public()["model"], fake.woken), ("qwen3:8b", ["qwen3:8b"]))
        k.set_model("gemma3:4b")
        self.assertTrue(wait_for(lambda: k.public()["model"] == "gemma3:4b" and k.public()["status"] == "ready"))
        k.get_ready(self.night())
        self.assertEqual(k.answers("coat", "blue")[1], "model")
        self.assertEqual(k.set_wanted(False)["status"], "off")
        self.assertEqual(k.answers("tea", "milk")[1], "written" if not k._jobs[("first", "tea")].done.is_set() else "model")

    def test_it_can_be_changed_while_the_first_one_is_still_loading(self):
        fake = FakeOllama()
        real, first = fake.chat, []

        def slowly(model, messages, max_tokens, **more):
            if max_tokens == 1 and not first:
                first.append(model)
                time.sleep(.1)
            return real(model, messages, max_tokens, **more)
        fake.chat = slowly
        k = self.keeper(fake, ready=False)
        self.assertTrue(wait_for(lambda: first))
        k.set_model("gemma3:4b")
        self.assertTrue(wait_for(lambda: k.public()["status"] == "ready" and k.public()["model"] == "gemma3:4b"), k.public())
        self.assertEqual(fake.woken, ["qwen3:8b", "gemma3:4b"])

    def test_only_a_web_address_is_taken_for_ollama(self):
        for bad in ("", None, "file:///etc/passwd", "ftp://x", "127.0.0.1:11434"):
            with self.assertRaises(ValueError):
                Ollama(bad)
        self.assertEqual(Ollama("http://127.0.0.1:11434/").base_url, "http://127.0.0.1:11434")


if __name__ == "__main__":
    unittest.main()
