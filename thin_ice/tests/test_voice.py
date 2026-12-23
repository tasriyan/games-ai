"""The opponent's choice and words: what the model is asked, what is done with its answer, and what
happens when it is slow, wrong, rude or not there at all."""
import json
import os
import tempfile
import time
import unittest

from thin_ice.bank.album import Album, ChoiceLog
from thin_ice.bank.lines import AHEAD, BEHIND, OPPONENTS, SMALL_TALK, built_in_lines
from thin_ice.bank.model import Ollama, pick_model
from thin_ice.bank.voice import BankVoice, clean_options, read_choice
from thin_ice.tests.fakes import Clock, FakeOllama, option, record, slate
from thin_ice.web.prefs import Prefs

FACTS = {"move": 9, "lead": 0}
LINE = "My hands are freezing and I want cocoa."


def answer(move, say=LINE):
    return json.dumps({"move": move, "say": say})


class VoiceCase(unittest.TestCase):
    def make(self, ollama=None, deadline=1.5, wake=True, **prefs):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.prefs = Prefs(os.path.join(self.dir.name, "prefs.json"))
        self.prefs.update(prefs)
        self.album = Album(os.path.join(self.dir.name, "album.json"))
        self.choices = ChoiceLog(os.path.join(self.dir.name, "choices.json"))
        self.ollama = ollama or FakeOllama()
        self.sent = []
        self.clock = Clock()
        self.voice = BankVoice(self.prefs, self.album, self.choices, lambda event, data: self.sent.append((event, data)), self.ollama,
                               deadline=deadline, clock=self.clock)
        if wake:
            self.voice._wake_now()
        return self.voice

    def turn(self, options=None, fallback=0, who="nils", game="g1", facts=None):
        return self.voice.choose({"who": who, "game": game, "fallback": fallback, "facts": FACTS if facts is None else facts,
                                  "options": options or slate()})

    def asked(self, n=-1):
        """What the model was asked: (the system message, the user's message)."""
        messages = self.ollama.asked[n][1]
        return messages[0][1], messages[-1][1]

    def settle(self):
        """Wait for a late answer to arrive."""
        for _ in range(100):
            if self.voice._busy == 0:
                return
            time.sleep(0.02)
        self.fail("the model never came back")


class ChoosingTest(VoiceCase):
    def test_the_model_picks_and_speaks(self):
        self.make(FakeOllama([answer("B")]))
        out = self.turn()
        self.assertEqual((out["ok"], out["pick"], out["say"]), (True, 1, LINE))
        self.assertEqual(out["by"], {"pick": "model", "say": "model"})
        self.assertEqual(out["model"], "bonsai-2:9b")
        self.assertEqual(out["why"], "")
        self.assertEqual(self.choices.all()["bonsai-2:9b"], {"asked": 1, "chose": 1, "strongest": 1, "late": 0, "ms": 0})

    def test_what_the_model_is_asked(self):
        self.make(FakeOllama([answer("A")]))
        self.turn()
        model, messages, max_tokens, json_reply = self.ollama.asked[0]
        self.assertEqual(model, "bonsai-2:9b")
        self.assertTrue(json_reply, "the reply has to be JSON")
        self.assertLessEqual(max_tokens, 120)
        system, user = self.asked()
        self.assertIn("You are Nils, nine years old", system)
        self.assertIn("frozen pond", system)
        self.assertIn('"move"', system)
        self.assertIn("It is move 9 of the game.", user)
        self.assertIn("A. Nf6 - brings a knight out to f6", user)
        self.assertIn("B. d5 - pushes a pawn to d5", user)
        self.assertIn("C. Be7", user)
        self.assertNotIn("D. ", user)
        self.assertNotIn("strongest", system + user, "which move the rules like best is not for the model to know")
        subject = user.split("as your own thought: ")[1].strip()
        self.assertIn(subject, SMALL_TALK["nils"], "a quiet turn gets a subject for small talk")

    def test_each_opponent_is_asked_as_themselves(self):
        self.make()
        for who, start in (("greta", "You are Greta"), ("ferryman", "You are the Ferryman")):
            self.turn(who=who)
            self.assertIn(start, self.asked()[0])

    def test_a_number_is_as_good_as_a_letter(self):
        self.assertEqual(read_choice('{"move": 2, "say": "x"}', 3), (1, "x"))
        self.assertEqual(read_choice('{"move": " c ", "say": "x"}', 3), (2, "x"))
        self.assertEqual(read_choice('Here you are: {"move": "A", "say": "x"} I hope that helps.', 3), (0, "x"))
        self.assertEqual(read_choice('{"move": "D", "say": "x"}', 3), (None, "x"), "D is not on a slate of three")
        self.assertEqual(read_choice('{"move": "D", "say": "x"}', 4), (3, "x"))
        for junk in ('{"move": 0}', '{"move": 4}', '{"move": true}', '{"move": "AB"}', '{"move": "Nf6"}', '{"move": null}', '{"say": "x"}',
                     "A", "", "[1]", '"A"', '{"move": "A"'):
            self.assertIsNone(read_choice(junk, 3)[0], junk)
        self.assertEqual(read_choice('{"move": "A", "say": 7}', 3), (0, ""))

    def test_a_slate_has_to_hold_together(self):
        self.assertEqual(len(clean_options(slate())), 3)
        self.assertEqual(clean_options(slate())[1], {"san": "d5", "note": "pushes a pawn to d5", "moment": "quiet", "strongest": True, "facts": {"piece": ""}})
        self.assertEqual(clean_options([option(note="a  note\n with   gaps")])[0]["note"], "a note with gaps")
        self.assertEqual(clean_options([option("Qxf7#", "queen takes", "mate"), option("O-O-O", "castles", "castle"), option("a8=Q+", "crowns", "promo")])[2]["san"], "a8=Q+")
        for bad in ([], slate() + slate(), "ABC", None, [option(moment="blunder")], [option(san="Nf6; drop")], [option(san="x")],
                    [option(san=None)], [option(note=None)], ["Nf6"], [option(), 7]):
            self.assertEqual(clean_options(bad), [], bad)
        self.make()
        self.assertFalse(self.turn(options=[option(moment="blunder")])["ok"])
        self.assertFalse(self.turn(who="stranger")["ok"])
        self.assertEqual(self.ollama.asked, [])

    def test_an_answer_that_names_no_move_falls_back_to_the_ponds_own_choice(self):
        for reply in ('{"move": "Z", "say": "Hello."}', "I would play the knight.", '{"move": "D", "say": ""}'):
            self.make(FakeOllama([reply]))
            out = self.turn(fallback=2)
            self.assertEqual((out["pick"], out["by"]["pick"], out["why"]), (2, "rules", "it did not name a move on the slate"), reply)
            self.assertEqual(self.choices.all()["bonsai-2:9b"]["chose"], 0)
        self.make(FakeOllama(['{"move": "Z", "say": "There is a fish under here."}']))
        out = self.turn(fallback=1)
        self.assertEqual((out["say"], out["by"]), ("There is a fish under here.", {"pick": "rules", "say": "model"}), "its line may still be said")
        self.make()
        self.assertEqual(self.turn(fallback=9)["pick"], 0, "a fallback that is not on the slate is not trusted either")

    def test_a_line_that_fails_the_checks_is_replaced_by_one_from_the_book(self):
        for bad in ("You will never get cold if I push my pawn to h6.", "Check! Run!", "I took your queen!", "I win!", "You are a stupid fool.",
                    "I am bringing my queen down to warm her feet.", ""):
            self.make(FakeOllama([answer("A", bad)]))
            out = self.turn()
            self.assertEqual(out["by"], {"pick": "model", "say": "builtin"}, bad)
            self.assertIn(out["say"], OPPONENTS["nils"]["lines"]["quiet"], bad)

    def test_a_move_that_takes_or_checks_gets_the_remark_that_belongs_to_it(self):
        mixed = [option(), option("Nxe4", "knight takes the player's pawn on e4", "took", "pawn"), option("Qh4+", "queen to h4, with check", "check")]
        self.make(FakeOllama([answer("B"), answer("C"), answer("A")]))
        took = self.turn(mixed)
        self.assertEqual(took["by"], {"pick": "model", "say": "builtin"})
        self.assertIn(took["say"], built_in_lines("nils", "took", {"piece": "pawn"}))
        check = self.turn(mixed)
        self.assertIn(check["say"], OPPONENTS["nils"]["lines"]["check"])
        quiet = self.turn(mixed)
        self.assertEqual((quiet["say"], quiet["by"]["say"]), (LINE, "model"), "on the quiet move its small talk stands")

    def test_checkmate_is_announced_from_the_book(self):
        self.make(FakeOllama([answer("A", "I love cocoa.")]))
        out = self.turn([option("Qh4#", "queen to h4, and that is checkmate", "mate"), option()])
        self.assertIn(out["say"], OPPONENTS["nils"]["lines"]["won"])

    def test_when_every_move_takes_the_same_piece_the_model_talks_about_taking_it(self):
        takes = [option("Nxe4", "knight takes the player's bishop on e4", "took", "bishop"), option("dxe4", "pawn takes the player's bishop on e4", "took", "bishop")]
        self.make(FakeOllama([answer("A", "Your bishop can sit with Greta now."), answer("B", "Your rook is mine."), answer("A", "You took my bishop!")]))
        out = self.turn(takes, who="nils")
        self.assertIn("as your own thought: I have just taken your bishop.", self.asked()[1])
        self.assertEqual((out["say"], out["by"]["say"]), ("Your bishop can sit with Greta now.", "model"))
        for _ in range(2):      # the wrong piece, then the wrong way round
            out = self.turn(takes)
            self.assertEqual(out["by"]["say"], "builtin")
            self.assertIn(out["say"], built_in_lines("nils", "took", {"piece": "bishop"}))

    def test_what_the_players_last_move_did_is_what_a_quiet_turn_is_about(self):
        self.make(FakeOllama([answer("A", "That bishop was cold anyway."), answer("A", "Stop chasing him!"), answer("B", "Hey, that was mine.")]))
        out = self.turn(facts={"move": 12, "lead": -330, "context": "lost", "piece": "bishop"})
        user = self.asked()[1]
        self.assertIn("The player has just taken your bishop.", user)
        self.assertIn("as your own thought: You have just taken my bishop.", user)
        self.assertEqual((out["say"], out["by"]["say"]), ("That bishop was cold anyway.", "model"))
        out = self.turn(facts={"move": 13, "lead": 0, "context": "checked"})
        self.assertIn("The player has just put your king in check.", self.asked()[1])
        self.assertEqual(out["say"], "Stop chasing him!")
        # A line from the book, when the model's is no good, is still about what happened.
        self.ollama.replies = [answer("A", "I took your bishop!")]
        out = self.turn(facts={"move": 14, "lead": -330, "context": "lost", "piece": "bishop"})
        self.assertIn(out["say"], built_in_lines("nils", "lost", {"piece": "bishop"}))
        self.assertEqual(self.turn(facts={"move": 15, "context": "won", "piece": "king"})["ok"], True, "an unknown context is ignored")
        self.assertNotIn("The player has just", self.asked()[1])

    def test_who_has_more_left_is_told_and_only_when_it_is_clear(self):
        self.make()
        self.turn(facts={"move": 20, "lead": 0})
        self.assertIn("You and the player have about the same left on the ice.", self.asked()[1])
        self.turn(facts={"move": 20, "lead": 250})
        self.assertIn("about the same left on the ice", self.asked()[1], "a pawn or two is not a lead worth telling")
        self.turn(facts={"move": 20, "lead": 500})
        self.assertIn("You have more left on the ice than the player, by about 5 pawns' worth.", self.asked()[1])
        self.turn(facts={"move": 20, "lead": -900})
        self.assertIn("The player has more left on the ice than you, by about 9 pawns' worth.", self.asked()[1])
        self.turn(facts={"move": "soon", "lead": "lots"})
        self.assertIn("It is move 1 of the game.", self.asked()[1])
        self.assertNotIn("left on the ice", self.asked()[1].split("The moves the rules allow you")[0], "what is not known is not guessed")

    def test_small_talk_about_being_ahead_only_comes_up_when_it_is_true(self):
        self.make()
        subjects = {"me": set(), "you": set(), "even": set()}
        for i in range(60):
            for lead, cp in (("me", 600), ("you", -600), ("even", 0)):
                self.turn(facts={"move": 20, "lead": cp}, game=f"g{i}")
                subjects[lead].add(self.asked()[1].split("as your own thought: ")[1].strip())
        self.assertIn(AHEAD, subjects["me"])
        self.assertIn(BEHIND, subjects["you"])
        self.assertFalse({AHEAD, BEHIND} & subjects["even"])
        self.assertNotIn(BEHIND, subjects["me"])
        self.assertNotIn(AHEAD, subjects["you"])

    def test_a_line_that_gets_wrong_who_is_ahead_is_not_said(self):
        self.make(FakeOllama([answer("A", "I'm well ahead of you now."), answer("A", "I'm well ahead of you now.")]))
        self.assertEqual(self.turn(facts={"move": 20, "lead": -600})["by"]["say"], "builtin")
        self.assertEqual(self.turn(facts={"move": 21, "lead": 600}, game="g2")["by"]["say"], "model")

    def test_with_one_move_on_the_slate_there_is_nothing_to_choose_but_still_something_to_say(self):
        self.make(FakeOllama([answer("C", "There is a fish under here.")]))
        out = self.turn([option("Kh8", "steps the king to h8")], facts={"move": 30, "context": "checked"})
        self.assertEqual((out["pick"], out["by"], out["why"]), (0, {"pick": "rules", "say": "model"}, "there was only one move on the slate"))
        self.assertEqual(out["say"], "There is a fish under here.")
        self.assertEqual(self.choices.all(), {}, "nothing was chosen, so nothing is counted")

    def test_the_same_line_is_not_said_twice_in_a_game(self):
        self.make(FakeOllama([answer("A"), answer("A"), answer("A")]))
        self.assertEqual(self.turn()["by"]["say"], "model")
        again = self.turn()
        self.assertEqual(again["by"]["say"], "builtin")
        self.assertNotEqual(again["say"], LINE)
        self.assertEqual(self.turn(game="g2")["by"]["say"], "model", "a new game starts with a clean slate")

    def test_the_subjects_for_small_talk_go_round_before_any_comes_back(self):
        self.make()
        seen = []
        for _ in range(7):
            self.turn()
            seen.append(self.asked()[1].split("as your own thought: ")[1].strip())
        self.assertEqual(len(set(seen)), 7)


class WithoutTheModelTest(VoiceCase):
    def test_turned_off_the_ponds_own_rules_choose_and_the_book_speaks(self):
        self.make(model=False)
        out = self.turn(fallback=2)
        self.assertEqual((out["pick"], out["by"], out["model"], out["why"]), (2, {"pick": "rules", "say": "builtin"}, "", "the model is turned off"))
        self.assertIn(out["say"], OPPONENTS["nils"]["lines"]["quiet"])
        self.assertEqual(self.ollama.asked, [])
        self.assertEqual(self.voice.public()["status"], "rules")
        self.assertEqual(self.choices.all(), {})

    def test_ollama_not_running(self):
        self.make(FakeOllama(down=True))
        public = self.voice.public()
        self.assertEqual((public["status"], public["model"], public["models"]), ("unreachable", "", []))
        self.assertIn("Ollama", public["detail"])
        self.assertNotIn("WinError", public["detail"])
        out = self.turn(fallback=1)
        self.assertEqual((out["pick"], out["by"]["pick"]), (1, "rules"))
        self.assertTrue(out["why"])
        self.assertEqual(self.sent[-1][0], "voice")

    def test_no_chat_model_installed(self):
        self.make(FakeOllama(models=()))
        self.assertEqual(self.voice.public()["status"], "none")
        self.assertIn("ollama pull", self.voice.public()["detail"])
        self.assertEqual(self.turn()["by"]["pick"], "rules")

    def test_still_waking_up(self):
        self.make(wake=False)
        out = self.turn()
        self.assertEqual((out["by"]["pick"], out["why"]), ("rules", "the model is still waking up"))

    def test_a_slow_model_is_not_waited_for(self):
        self.make(FakeOllama([answer("C")], delay=0.5), deadline=0.1)
        started = time.monotonic()
        out = self.turn(fallback=1)
        self.assertLess(time.monotonic() - started, 0.4)
        self.assertEqual((out["pick"], out["by"]), (1, {"pick": "rules", "say": "builtin"}))
        self.assertEqual(out["why"], "it took longer than 0.1 seconds")
        self.assertEqual(self.voice.public()["status"], "unreachable")
        self.assertIn("longer than 0.1 seconds", self.voice.public()["detail"])
        self.assertEqual(self.choices.all()["bonsai-2:9b"], {"asked": 1, "chose": 0, "strongest": 0, "late": 1, "ms": 0})
        # While that answer is still on its way, the model is not asked again.
        self.assertEqual(self.turn()["why"], "the model is still busy with an earlier question")
        self.settle()
        self.assertEqual(len(self.ollama.asked), 1)
        # It answered, only too late: it is tried again after a short while, not a long one.
        self.clock.now += 4
        self.assertEqual(self.turn()["by"]["pick"], "rules")
        self.clock.now += 2
        self.ollama.delay = 0
        self.ollama.replies = [answer("B")]
        out = self.turn()
        self.assertEqual((out["pick"], out["by"]["pick"]), (1, "model"))
        self.assertEqual(self.voice.public()["status"], "ready")

    def test_a_model_that_fails_is_left_alone_for_a_while_then_tried_again(self):
        self.make(FakeOllama(broken=True))
        out = self.turn(fallback=2)
        self.assertEqual((out["pick"], out["by"]["pick"], out["why"]), (2, "rules", "it could not be reached"))
        self.assertEqual(self.voice.public()["status"], "unreachable")
        self.turn()
        self.assertEqual(len(self.ollama.asked), 1, "not asked again straight away")
        self.clock.now += 21
        self.ollama.broken = False
        self.ollama.replies = [answer("B")]
        self.assertEqual(self.turn()["by"]["pick"], "model")
        self.assertEqual(self.voice.public()["status"], "ready")
        self.assertEqual([data["status"] for event, data in self.sent if event == "voice"], ["ready", "unreachable", "ready"],
                         "and the page is told each time")

    def test_an_empty_answer_counts_as_no_answer(self):
        self.make(FakeOllama(["   "]))
        out = self.turn(fallback=1)
        self.assertEqual((out["pick"], out["why"]), (1, "it sent nothing back"))


class ModelTest(VoiceCase):
    def test_which_model_is_used(self):
        self.assertEqual(pick_model(["qwen3:8b", "gemma3:4b", "bonsai-2:9b", "llama3.2:latest"]), "bonsai-2:9b")
        self.assertEqual(pick_model(["llama3.2:latest", "qwen3:8b", "gemma3:4b"]), "gemma3:4b")
        self.assertEqual(pick_model(["llama3.2:latest", "qwen3:8b"]), "qwen3:8b")
        self.assertEqual(pick_model(["mistral-small3.1:latest", "llama3.2:latest"]), "mistral-small3.1:latest")
        self.assertEqual(pick_model([]), "")
        self.assertEqual(pick_model(["bonsai-2:9b", "llama3.2:latest"], "llama3.2"), "llama3.2:latest")
        self.assertEqual(pick_model(["bonsai-2:9b", "qwen3:8b"], "qwen3:8b"), "qwen3:8b")
        self.assertEqual(pick_model(["bonsai-2:9b", "qwen3:8b"], "gone:1b"), "bonsai-2:9b", "a model that is no longer there is not waited for")

    def test_the_model_is_loaded_before_the_first_turn(self):
        self.make()
        self.assertEqual(self.ollama.woken, ["bonsai-2:9b"])
        public = self.voice.public()
        self.assertEqual((public["status"], public["model"], public["wanted"], public["deadline"]), ("ready", "bonsai-2:9b", True, 1.5))
        self.assertEqual(public["models"], self.ollama.installed)
        self.assertEqual([data["status"] for event, data in self.sent if event == "voice"], ["ready"])

    def test_the_player_can_pick_another_model_and_turn_it_off_and_on(self):
        self.make()
        self.voice.set_model("gemma3:4b")
        self.voice._wake_now()
        self.assertEqual((self.voice.public()["model"], self.prefs.get("model_name")), ("gemma3:4b", "gemma3:4b"))
        self.turn()
        self.assertEqual(self.ollama.asked[-1][0], "gemma3:4b")
        self.assertEqual(self.voice.set_wanted(False)["status"], "rules")
        self.assertEqual(self.sent[-1][1]["status"], "rules")
        self.assertFalse(self.prefs.get("model"))
        self.assertEqual(self.turn()["by"]["pick"], "rules")
        self.voice.set_wanted(True)
        for _ in range(100):
            if self.voice.public()["status"] == "ready":
                break
            time.sleep(0.02)
        self.assertEqual(self.turn(game="g2")["by"]["pick"], "model")

    def test_the_real_client_takes_a_web_address_and_nothing_else(self):
        self.assertEqual(Ollama("http://127.0.0.1:11434/").base_url, "http://127.0.0.1:11434")
        self.assertEqual(Ollama(" http://localhost:11434 ").base_url, "http://localhost:11434")
        for not_one in ("file:///etc/passwd", "127.0.0.1:11434", "ftp://127.0.0.1", "", None):
            with self.assertRaises(ValueError, msg=not_one):
                Ollama(not_one)


class SayingTest(VoiceCase):
    def test_a_greeting_from_the_model_with_the_score_in_mind(self):
        self.make(FakeOllama(["Ready? I have cocoa and you don't."]))
        self.album.keep(record("nils", "won"), "old-1")
        out = self.voice.say({"who": "nils", "moment": "hello", "game": "g1"})
        self.assertEqual(out, {"ok": True, "say": "Ready? I have cocoa and you don't.", "by": "model"})
        system, user = self.asked()
        self.assertIn("You are Nils", system)
        self.assertIn("Your thought: We are starting a new game of chess on the pond.", user)
        self.assertIn("Of the 1 game we have finished, I have won 0 and you have won 1.", user)
        self.assertFalse(self.ollama.asked[0][3], "a remark is plain text, not JSON")

    def test_the_end_of_a_game_is_never_handed_to_the_wrong_side(self):
        self.make(FakeOllama(["Well done, you won!", "He fell in! Get him a blanket, quick!", "I won, of course."]))
        wrong = self.voice.say({"who": "nils", "moment": "won", "game": "g1"})
        self.assertEqual(wrong["by"], "builtin")
        self.assertIn(wrong["say"], OPPONENTS["nils"]["lines"]["won"])
        self.assertIn("I have won this game and you have lost it", self.asked()[1])
        self.assertNotIn("Also in your mind", self.asked()[1], "the old score has no place in the last word of a game")
        right = self.voice.say({"who": "nils", "moment": "won", "game": "g2"})
        self.assertEqual(right["by"], "model")
        lost = self.voice.say({"who": "greta", "moment": "beaten", "game": "g3"})
        self.assertEqual(lost["by"], "builtin")
        self.assertIn(lost["say"], OPPONENTS["greta"]["lines"]["beaten"])

    def test_moments_on_a_turn_are_not_put_to_the_model_here(self):
        self.make()
        out = self.voice.say({"who": "ferryman", "moment": "took", "facts": {"piece": "rook"}, "game": "g1"})
        self.assertEqual(out["by"], "builtin")
        self.assertIn(out["say"], built_in_lines("ferryman", "took", {"piece": "rook"}))
        self.assertEqual(self.ollama.asked, [])
        self.assertFalse(self.voice.say({"who": "ferryman", "moment": "sneeze"})["ok"])
        self.assertFalse(self.voice.say({"who": "stranger", "moment": "hello"})["ok"])

    def test_without_a_model_the_book_speaks(self):
        self.make(model=False)
        for moment in ("hello", "back", "won", "beaten", "draw", "gaveup", "youquit"):
            out = self.voice.say({"who": "greta", "moment": moment, "game": moment})
            self.assertEqual(out["by"], "builtin")
            self.assertIn(out["say"], OPPONENTS["greta"]["lines"][moment])

    def test_a_greeting_does_not_keep_the_player_waiting(self):
        self.make(FakeOllama(["Too late to matter."], delay=3.2), deadline=6)
        started = time.monotonic()
        out = self.voice.say({"who": "greta", "moment": "hello", "game": "g1"})
        self.assertLess(time.monotonic() - started, 3.0)
        self.assertEqual(out["by"], "builtin")


class ChatTest(VoiceCase):
    def chat(self, message="Are you cold?", who="greta", **facts):
        return self.voice.chat({"who": who, "message": message, "facts": {"move": 14, "lead": 0, **facts}})

    def test_the_opponent_answers_what_was_asked(self):
        self.make(FakeOllama(["Never, dear. I stand by the urn."]))
        out = self.chat(mine=1200, theirs=1500, lead=300)
        self.assertEqual(out, {"ok": True, "say": "Never, dear. I stand by the urn.", "by": "model"})
        messages = self.ollama.asked[0][1]
        self.assertIn("You are Greta", messages[0][1])
        self.assertIn("How the game stands right now:", messages[0][1])
        self.assertEqual(messages[-1], ("user", "Are you cold?"))

    def test_the_last_few_things_said_are_remembered_within_a_game(self):
        self.make()
        for i in range(6):
            self.ollama.replies = [f"Answer number {'abcdef'[i]}, dear."]
            self.chat(f"Question {'abcdef'[i]}?")
        roles = [role for role, _ in self.ollama.asked[-1][1]]
        self.assertEqual(roles, ["system"] + ["user", "assistant"] * 4 + ["user"])
        self.assertEqual(self.ollama.asked[-1][1][1], ("user", "Question b?"))
        self.turn(game="another")
        self.chat("And now?")
        self.assertEqual([role for role, _ in self.ollama.asked[-1][1]], ["system", "user"], "a new game forgets the old talk")

    def test_a_rude_or_wrong_way_round_answer_is_waved_off(self):
        self.make(FakeOllama(["Shut up and play.", "I'm well ahead, dear."]))
        for facts in ({}, {"lead": -600}):
            out = self.chat(**facts)
            self.assertEqual(out["by"], "builtin")
            self.assertIn(out["say"], OPPONENTS["greta"]["lines"]["shrug"])
        self.chat("Still there?")
        self.assertEqual(len(self.ollama.asked[-1][1]), 2, "what was not said is not remembered either")

    def test_nothing_is_said_to_be_taken_while_every_piece_is_still_on_the_ice(self):
        self.make(FakeOllama(["No, I am warm. I just took a piece for tea!", "No, I am warm. I just took a piece for tea!"]))
        out = self.chat(taken=0)
        self.assertIn("Nothing has been taken yet", self.ollama.asked[0][1][0][1])
        self.assertEqual(out["by"], "builtin")
        self.assertEqual(self.chat(taken=3)["by"], "model", "later in a game it may well be true")
        self.assertNotIn("Nothing has been taken yet", self.ollama.asked[1][1][0][1])

    def test_only_a_model_can_answer(self):
        self.make(model=False)
        out = self.chat()
        self.assertEqual((out["ok"], out["error"]), (False, "Greta can only answer when a model writes the words. Turn the model on first."))
        self.make(FakeOllama(down=True))
        self.assertIn("Greta cannot answer just now", self.chat()["error"])
        self.make(FakeOllama(broken=True))
        self.assertIn("Greta did not answer", self.chat()["error"])
        self.make()
        self.assertFalse(self.chat("   ")["ok"])
        self.assertFalse(self.chat(who="stranger")["ok"])
        self.chat("x" * 1000)
        self.assertEqual(len(self.ollama.asked[-1][1][-1][1]), 300)


class NamingTest(VoiceCase):
    def test_a_finished_game_is_put_to_the_model_for_a_name(self):
        self.make(FakeOllama(['{"name": "Lanterns on the Bank"}']))
        name = self.voice.name_game(record("nils", "lost", plies=130), ["First Frost", "Pony Tracks"])
        self.assertEqual(name, "Lanterns on the Bank")
        model, messages, max_tokens, json_reply = self.ollama.asked[0]
        self.assertTrue(json_reply)
        self.assertIn("long and slow", messages[1][1])
        self.assertIn("wistful", messages[1][1])
        self.assertIn("These names are taken: First Frost, Pony Tracks.", messages[1][1])
        self.assertNotIn("Nils", messages[0][1] + messages[1][1], "a name is not about who played")

    def test_no_name_when_the_model_has_none(self):
        for ollama in (FakeOllama(["Lanterns"]), FakeOllama(['["Lanterns"]']), FakeOllama(['{"title": "Lanterns"}']), FakeOllama(broken=True)):
            self.make(ollama)
            self.assertEqual(self.voice.name_game(record(), []), "")
        self.make(model=False)
        self.assertEqual(self.voice.name_game(record(), []), "")
        self.assertEqual(self.ollama.asked, [])


if __name__ == "__main__":
    unittest.main()
