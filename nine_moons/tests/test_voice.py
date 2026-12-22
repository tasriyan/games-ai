"""Her voice: when she speaks, who writes the line, and what happens when the model is slow or down."""
import json
import os
import tempfile
import threading
import time
import unittest

from nine_moons.moon import voice as voice_module
from nine_moons.moon.almanac import Almanac
from nine_moons.moon.lines import LINES
from nine_moons.moon.voice import MoonVoice, read_ai_settings, tidy
from nine_moons.web.prefs import Prefs

NIGHT = "2026-12-20"   # the Cold Moon
FACTS = {"suns": 7, "moons": 6, "to_place": 0, "moves": 24}


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Model:
    """Stands in for the AI model."""

    def __init__(self, reply="A fair line. Take your moon.", delay=0.0, fail=False):
        self.reply, self.delay, self.fail = reply, delay, fail
        self.calls = []

    def connect(self, settings):
        self.settings = settings
        return self.invoke

    def invoke(self, messages, max_tokens):
        self.calls.append(messages)
        if self.delay:
            time.sleep(self.delay)
        if self.fail:
            raise ConnectionError("no route to the model")
        return self.reply


class VoiceTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.settings_file = os.path.join(self.dir.name, "game.json")
        self.write_settings({"provider": "OpenAI", "model": "test-model", "api_key": "sk-test-not-a-real-key"})
        self.said = []
        self.events = []
        self.heard = threading.Event()
        self.clock = Clock()
        self._deadlines = (voice_module.DEADLINE_SECONDS, voice_module.FINAL_DEADLINE_SECONDS)
        voice_module.DEADLINE_SECONDS = 0.15
        voice_module.FINAL_DEADLINE_SECONDS = 0.15

    def tearDown(self):
        voice_module.DEADLINE_SECONDS, voice_module.FINAL_DEADLINE_SECONDS = self._deadlines
        self.dir.cleanup()

    def write_settings(self, ai):
        with open(self.settings_file, "w", encoding="utf-8") as f:
            json.dump({"player": {"name": "A Player"}, "ai": ai}, f)

    def send(self, event, data):
        self.events.append((event, dict(data)))
        if event == "say":
            self.said.append(dict(data))
            self.heard.set()

    def make(self, model=None, wanted=True):
        prefs = Prefs(os.path.join(self.dir.name, "prefs.json"))
        prefs.update({"model": wanted})
        self.almanac = Almanac(os.path.join(self.dir.name, "almanac.json"))
        self.model = model or Model()
        voice = MoonVoice(self.settings_file, self.almanac, prefs, self.send, connect=self.model.connect, clock=self.clock)
        voice.start()
        for _ in range(200):
            if voice.public()["status"] != "starting":
                break
            time.sleep(0.01)
        return voice

    def hear(self, count=1, timeout=2.0):
        end = time.time() + timeout
        while len(self.said) < count and time.time() < end:
            time.sleep(0.01)
        self.assertGreaterEqual(len(self.said), count, self.said)
        return self.said[count - 1]

    def test_the_model_writes_her_line(self):
        voice = self.make(Model(reply='The Cold Moon: "A fair line. *nods* Take your moon."'))
        self.assertEqual(voice.public()["status"], "ready")
        self.assertEqual(voice.moment("sun_mill", FACTS, NIGHT, "g1"), {"ok": True, "spoke": True, "waiting": True})
        said = self.hear()
        self.assertEqual(said["text"], "A fair line. Take your moon.")
        self.assertEqual((said["source"], said["beat"], said["game"], said["night"]), ("model", "sun_mill", "g1", NIGHT))

    def test_what_the_model_is_told(self):
        voice = self.make()
        voice.moment("sun_mill_slip", FACTS, NIGHT, "g1")
        self.hear()
        system, user = [content for _, content in self.model.calls[-1]]
        self.assertIn("the Cold Moon", system)
        self.assertIn("curt, dry and exact", system)
        self.assertIn("90 percent lit", system)
        self.assertIn("could have blocked", user)
        self.assertIn("the mistake was the Moon's own", user)
        self.assertNotRegex(user.split("Remarks in the right spirit")[0], r"\b(six|seven) (suns|moons)", "counts are left out of an alignment")
        self.assertNotIn("A Player", system + user, "the player's name is not sent")
        self.assertNotIn("sk-test", system + user)

    def test_she_is_told_her_record_when_a_game_begins_and_ends(self):
        voice = self.make()
        self.almanac.record(NIGHT, "sun", "earlier")
        voice.moment("hello", {}, NIGHT, "g2")
        self.hear(1)
        self.assertIn("the player has won 1, you have won 0", self.model.calls[-1][1][1])
        voice.moment("moon_wins", FACTS, NIGHT, "g2")
        self.hear(2)
        self.assertIn("Counting tonight", self.model.calls[-1][1][1])

    def test_a_slow_model_is_not_waited_for(self):
        voice = self.make(Model(delay=0.6))
        voice.moment("sun_mill", FACTS, NIGHT, "g1")
        said = self.hear()
        self.assertEqual(said["source"], "builtin")
        self.assertIn(said["text"], LINES["cold"]["sun_mill"])
        time.sleep(0.8)
        self.assertEqual(len(self.said), 1, "a late answer to an ordinary moment is dropped")

    def test_a_late_answer_may_still_replace_the_line_that_ends_the_game(self):
        voice = self.make(Model(reply="Two suns. Good night.", delay=0.5))
        voice.moment("moon_wins", dict(FACTS, suns=2), NIGHT, "g1")
        self.assertEqual(self.hear(1)["source"], "builtin")
        self.assertEqual(self.hear(2)["text"], "Two suns. Good night.")

    def test_but_not_once_a_new_game_has_begun(self):
        voice = self.make(Model(delay=0.5))
        voice.moment("moon_wins", FACTS, NIGHT, "g1")
        self.hear(1)
        self.model.delay = 0
        voice.moment("hello", {}, NIGHT, "g2")
        self.hear(2)
        time.sleep(0.7)
        self.assertEqual([s["beat"] for s in self.said], ["moon_wins", "hello"])

    def test_when_the_model_fails_a_built_in_line_is_said_and_it_is_left_alone_for_a_while(self):
        voice = self.make(Model(fail=True))
        voice.moment("sun_mill", FACTS, NIGHT, "g1")
        self.assertEqual(self.hear(1)["source"], "builtin")
        for _ in range(100):
            if voice.public()["status"] == "unreachable":
                break
            time.sleep(0.01)
        self.assertEqual(voice.public()["status"], "unreachable")
        self.assertEqual(voice.moment("moon_mill", FACTS, NIGHT, "g1"), {"ok": True, "spoke": True, "waiting": False})
        self.assertEqual(len(self.model.calls), 1, "no second call straight after a failure")
        self.model.fail = False
        self.clock.now += voice_module.RETRY_SECONDS + 1
        voice.moment("sun_mill", FACTS, NIGHT, "g1")
        self.assertEqual(self.hear(3)["source"], "model")
        self.assertEqual(voice.public()["status"], "ready")

    def test_the_model_is_shown_lines_in_the_right_spirit(self):
        voice = self.make()
        voice.moment("moon_blocks", FACTS, NIGHT, "g1")
        self.hear()
        user = self.model.calls[-1][1][1]
        self.assertIn('Remarks in the right spirit: "No." / "Not there."', user)
        self.assertIn("The player's line is blocked", user)

    def test_a_remark_that_blames_without_proof_is_not_used(self):
        voice = self.make(Model(reply="You should have seen that coming."))
        voice.moment("moon_mill", FACTS, NIGHT, "g1")     # the board did not prove a mistake
        said = self.hear()
        self.assertEqual(said["source"], "builtin")
        self.assertIn(said["text"], LINES["cold"]["moon_mill"])
        voice.moment("moon_mill_gift", FACTS, NIGHT, "g1")   # here it did
        self.assertEqual(self.hear(2)["text"], "You should have seen that coming.")
        self.model.reply = "My mistake. It will not happen again."
        voice.moment("sun_mill", FACTS, NIGHT, "g1")
        self.assertEqual(self.hear(3)["source"], "builtin")
        voice.moment("sun_mill_slip", FACTS, NIGHT, "g1")
        self.assertEqual(self.hear(4)["source"], "model")

    def test_a_remark_with_a_wrong_count_is_not_used(self):
        voice = self.make(Model(reply="You have two suns left."))
        voice.moment("moon_mill", FACTS, NIGHT, "g1")          # the player has seven
        self.assertEqual(self.hear(1)["source"], "builtin")
        voice.moment("moon_wins", dict(FACTS, suns=2), NIGHT, "g1")
        self.assertEqual(self.hear(2)["text"], "You have two suns left.")
        self.model.reply = "Three moons in a row, and nine suns to choose from."
        voice.moment("moon_mill", FACTS, NIGHT, "g1")
        self.assertEqual(self.hear(3)["source"], "model", "three and nine are not read as counts")

    def test_an_answer_she_cannot_say_is_replaced(self):
        voice = self.make(Model(reply="word " * 60))
        voice.moment("sun_mill", FACTS, NIGHT, "g1")
        said = self.hear()
        self.assertTrue(said["source"] == "builtin" or len(said["text"]) <= voice_module.MAX_CHARS, said)

    def test_small_remarks_keep_their_distance_and_big_ones_always_come(self):
        voice = self.make(wanted=False)
        self.assertEqual(voice.public()["status"], "builtin")
        self.assertTrue(voice.moment("sun_blocks", FACTS, NIGHT, "g1")["spoke"])
        self.assertFalse(voice.moment("moon_blocks", FACTS, NIGHT, "g1")["spoke"])
        self.assertTrue(voice.moment("moon_mill", FACTS, NIGHT, "g1")["spoke"])
        self.assertFalse(voice.moment("sun_missed", FACTS, NIGHT, "g1")["spoke"])
        self.clock.now += voice_module.MIN_GAP_SECONDS + 0.1
        self.assertTrue(voice.moment("sun_missed", FACTS, NIGHT, "g1")["spoke"])
        self.assertTrue(voice.moment("moon_wins", FACTS, NIGHT, "g1")["spoke"])
        self.assertEqual([s["beat"] for s in self.said], ["sun_blocks", "moon_mill", "sun_missed", "moon_wins"])
        self.assertEqual(self.model.calls, [], "built-in lines never call the model")

    def test_each_month_speaks_in_her_own_voice(self):
        voice = self.make(wanted=False)
        voice.moment("eclipse", FACTS, "2027-01-15", "g1")
        self.assertIn(self.hear()["text"], LINES["wolf"]["eclipse"])

    def test_nonsense_is_refused(self):
        voice = self.make(wanted=False)
        self.assertFalse(voice.moment("victory_dance", FACTS, NIGHT, "g1")["ok"])
        self.assertFalse(voice.moment("hello", FACTS, "never", "g1")["ok"])
        self.assertEqual(self.said, [])

    def test_no_model_set_up(self):
        os.remove(self.settings_file)
        voice = self.make()
        self.assertEqual(voice.public()["status"], "none")
        voice.moment("hello", {}, NIGHT, "g1")
        self.assertEqual(self.hear()["source"], "builtin")

    def test_a_missing_key_is_said_plainly_and_the_key_is_never_shown(self):
        self.write_settings({"provider": "Anthropic", "model": "claude-test", "api_key": "---------"})
        voice = self.make()
        self.assertEqual(voice.public()["status"], "error")
        self.assertIn("needs an API key", voice.public()["detail"])
        self.write_settings({"provider": "OpenAI", "model": "test-model", "api_key": "sk-test-not-a-real-key"})
        self.assertEqual(read_ai_settings(self.settings_file)["api_key"], "sk-test-not-a-real-key")
        voice = self.make()
        self.assertNotIn("sk-test", json.dumps(voice.public()) + json.dumps(self.events))
        self.assertEqual(voice.public()["model"], "test-model")

    def test_switching_her_words(self):
        voice = self.make()
        self.assertEqual(voice.set_wanted(False)["status"], "builtin")
        voice.moment("hello", {}, NIGHT, "g1")
        self.assertEqual(self.hear(1)["source"], "builtin")
        voice.set_wanted(True)
        for _ in range(200):
            if voice.public()["status"] == "ready":
                break
            time.sleep(0.01)
        voice.moment("hello", {}, NIGHT, "g2")
        self.assertEqual(self.hear(2)["source"], "model")

    def test_she_answers_when_spoken_to(self):
        voice = self.make(Model(reply="I do not chat. I win."))
        self.assertEqual(voice.chat("  Are you   always this cold? ", NIGHT, FACTS), {"ok": True})
        said = self.hear()
        self.assertEqual((said["kind"], said["text"]), ("chat", "I do not chat. I win."))
        self.assertIn("The player says: Are you always this cold?", self.model.calls[-1][-1][1])
        self.assertIn("seven suns", self.model.calls[-1][-1][1])
        self.assertIn("The game is under way", self.model.calls[-1][-1][1])
        voice_after = dict(FACTS, ended=1)
        for _ in range(100):
            if not voice._chatting:
                break
            time.sleep(0.01)
        voice.chat("And tomorrow?", NIGHT, voice_after)
        self.hear(2)
        self.assertEqual(len(self.model.calls[-1]), 4, "she is reminded of what was just said")
        self.assertIn("The player won and the Moon lost", self.model.calls[-1][-1][1])

    def test_she_cannot_answer_without_a_model(self):
        voice = self.make(wanted=False)
        answer = voice.chat("Hello?", NIGHT, FACTS)
        self.assertFalse(answer["ok"])
        self.assertIn("model", answer["error"])
        self.assertFalse(voice.chat("   ", NIGHT, FACTS)["ok"])

    def test_tidying(self):
        self.assertEqual(tidy("<think>hmm</think>\n\"Blocked. Sensible.\""), "Blocked. Sensible.")
        self.assertEqual(tidy("Moon: No ."), "No.")
        self.assertEqual(tidy("Not there. \U0001F319\n\nNote: I stayed in character."), "Not there.")
        long = tidy("This is a sentence. " * 20)
        self.assertLessEqual(len(long), voice_module.MAX_CHARS)
        self.assertTrue(long.endswith("."))


if __name__ == "__main__":
    unittest.main()
