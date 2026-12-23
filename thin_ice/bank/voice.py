"""
The opponent's choice and the opponent's words.

The rules live in the page. For each of the opponent's turns the page works out every legal move,
scores them, keeps the few that go on this opponent's slate, and sends them here. A small local model
is asked to pick one by its letter and to say a line. If it answers in time with a letter that is on
the slate, that move is played. Otherwise the move the page's own rules preferred is played, and a
built-in line is said. Either way the opponent never plays a move the rules did not offer, and never
keeps the player waiting.
"""
import collections
import json
import logging
import random
import re
import threading
import time

from thin_ice.bank.lines import (
    AHEAD, ASK_THE_MODEL, BEHIND, CONTEXTS, ENDINGS, MOMENTS, ON_A_MOVE, OPPONENTS, POND, SMALL_TALK, built_in_line, clean_vars,
    describe, fair, says_taking, tidy, true_to_move, usable)
from thin_ice.bank.model import pick_model

logger = logging.getLogger(__name__)

RETRY_SECONDS = 20.0            # after a failed call, how long before the model is tried again
RETRY_AFTER_LATE_SECONDS = 5.0  # after a call that did answer, only too late
SAY_DEADLINE_SECONDS = 2.5      # a line outside their turn
CHAT_DEADLINE_SECONDS = 9.0     # the player asked, so they will wait a little
NAME_DEADLINE_SECONDS = 5.0
MAX_OPTIONS = 4
HISTORY_TURNS = 4
LETTERS = "ABCD"
CLEAR_LEAD = 300                # about a knight: less than this and nobody is said to be ahead

CHOICE_RULES = (
    "The rules of chess have already worked out which moves you may play. You do two things: you choose one of them "
    "by its letter, and you say one line to the player.\n"
    "Reply with JSON only, with two keys: \"move\", the letter of the move you choose, and \"say\", your line.\n"
    "Your line:\n"
    "- At most 14 words, in your own voice. You are talking to the player: say \"you\", never \"the player\".\n"
    "- It is talk across the pond on the subject you are given, put in your own words. The subject is written as "
    "your own thought: in it \"I\" is you and \"you\" is the player. Keep who did what exactly as it says.\n"
    "- It never describes the move you chose, and never names a square.\n"
    "- Plain words only: no emojis, no stage directions, no letters of moves, no numbers.\n")

SAY_RULES = (
    "You will be given one thought of your own about what just happened. In it \"I\" is you and \"you\" is the player. "
    "Say it to the player as ONE short remark in your own voice.\n"
    "Rules:\n"
    "- At most 14 words. One or two short sentences.\n"
    "- Keep who did what exactly as the thought says. If I won, I won; if you won, you won.\n"
    "- Only the words you speak: no quotation marks, no emojis, no actions, no name label.\n"
    "- Add nothing you were not told. Do not invent moves, squares or scores.\n")

CHAT_RULES = (
    "The player calls something to you across the pond while you play. Answer what they said, in your own voice: "
    "you are \"I\", and the player is \"you\".\n"
    "Rules:\n"
    "- At most 20 words. One or two short sentences.\n"
    "- Plain text only: no quotation marks, no emojis, no stage directions, no name label.\n"
    "- If they ask about the game, use only what you were told about it. Never tell them which move to play.\n")

NAME_RULES = (
    "You give names to games of chess that were played on a frozen pond, the way a painter names a winter picture. "
    "A name is two to four plain English words. Never a person's name, never a number, never the word chess. "
    "Reply with JSON only: {\"name\": \"the name\"}")

# What a game is named after: something on the bank, coloured by how the game went.
NAME_THEMES = ("frost", "skates", "the tea urn", "the far bank", "the reeds", "lanterns", "snow on the pines", "the jetty",
               "a pony's tracks", "the thaw", "woodsmoke", "mittens", "the fishing hut", "the kettle", "dusk", "the north wind")
NAME_MOODS = {"won": "bright", "lost": "wistful", "draw": "calm"}


def persona(who: str) -> str:
    return OPPONENTS[who]["persona"] + "\n" + POND + "\n\n"


def clean_options(given) -> list:
    """The slate the page sends, each move as {san, note, moment, strongest, facts}. Empty when it does not hold together."""
    if not isinstance(given, list) or not 1 <= len(given) <= MAX_OPTIONS:
        return []
    options = []
    for item in given:
        if not isinstance(item, dict):
            return []
        san, note, moment = item.get("san"), item.get("note"), item.get("moment")
        if not isinstance(san, str) or not isinstance(note, str) or moment not in ON_A_MOVE:
            return []
        if not re.fullmatch(r"[A-Za-z0-9+#=-]{2,8}", san):
            return []
        options.append({"san": san, "note": " ".join(note.split())[:160], "moment": moment,
                        "strongest": item.get("strongest") is True, "facts": clean_vars(item)})
    return options


def read_choice(text: str, count: int):
    """What a model's reply chose: (index or None, the line it said)."""
    try:
        data = json.loads(text)
    except ValueError:
        found = re.search(r"\{.*\}", text or "", re.DOTALL)
        try:
            data = json.loads(found.group(0)) if found else {}
        except ValueError:
            data = {}
    if not isinstance(data, dict):
        return None, ""
    move, index = data.get("move"), None
    if isinstance(move, str) and len(move.strip()) == 1 and move.strip().upper() in LETTERS[:count]:
        index = LETTERS.index(move.strip().upper())
    elif isinstance(move, int) and not isinstance(move, bool) and 1 <= move <= count:
        index = move - 1
    say = data.get("say")
    return index, say if isinstance(say, str) else ""


class BankVoice:
    def __init__(self, prefs, album, choices, send, ollama, deadline: float = 5.0, clock=time.monotonic):
        """send(event_name, data) delivers something to every open page."""
        self._prefs = prefs
        self._album = album
        self._choices = choices
        self._send = send
        self._ollama = ollama
        self._deadline = deadline
        self._clock = clock

        self._lock = threading.Lock()
        self._status = "starting"   # none | starting | ready | unreachable | error
        self._detail = ""
        self._model = ""
        self._models = []
        self._waking = False
        self._failed_at = -1e9
        self._busy = 0              # calls to the model that have not come back yet

        self._game = ""
        self._topics = collections.deque(maxlen=7)
        self._said = collections.deque(maxlen=8)
        self._history = []
        self._chatting = False

    # ------------------------------------------------------------------ what the page can ask for

    def public(self) -> dict:
        wanted = bool(self._prefs.get("model"))
        return {
            "wanted": wanted,
            "status": self._status if wanted else "rules",   # rules | none | starting | ready | unreachable | error
            "detail": self._detail,
            "model": self._model,
            "models": list(self._models),
            "deadline": self._deadline,
            "choices": self._choices.all(),
        }

    def start(self):
        """Find and load the model in the background so the window opens straight away."""
        if self._prefs.get("model"):
            self._wake()

    def set_wanted(self, wanted: bool) -> dict:
        self._prefs.update({"model": bool(wanted)})
        if wanted:
            self._wake()
        else:
            self._send("voice", self.public())
        return self.public()

    def set_model(self, name: str) -> dict:
        self._prefs.update({"model_name": name})
        if self._prefs.get("model"):
            self._wake()
        return self.public()

    def choose(self, data: dict) -> dict:
        """The opponent's turn: which move on the slate is played, and what is said with it."""
        who = data.get("who")
        options = clean_options(data.get("options"))
        fallback = data.get("fallback")
        if who not in OPPONENTS or not options:
            return {"ok": False, "error": "That is not a slate."}
        if not isinstance(fallback, int) or isinstance(fallback, bool) or not 0 <= fallback < len(options):
            fallback = 0
        self._new_game(str(data.get("game") or "")[:64])
        facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}
        lead = _lead(facts)

        # What their line is to be about. When every move on the slate leads to the same moment, that moment.
        # Otherwise what the player's last move did to them, if anything. Otherwise it is a quiet turn and
        # they are handed a subject for small talk.
        same = len({(option["moment"], option["facts"]["piece"]) for option in options}) == 1
        context = facts.get("context") if facts.get("context") in CONTEXTS else ""
        context_facts = clean_vars(facts)
        if same and options[0]["moment"] not in ("quiet", "mate"):
            about, about_facts = options[0]["moment"], options[0]["facts"]
        elif context:
            about, about_facts = context, context_facts
        else:
            about, about_facts = "quiet", context_facts
        subject = self._small_talk(who, lead) if about == "quiet" else describe(about, about_facts)

        # With one move on the slate there is nothing to choose, but they still have something to say about it.
        pick, line, why, ms, late = None, "", "", 0, False
        forced = len(options) == 1
        asked = self._usable()
        if asked:
            text, ms, error = self._ask(self._choice_messages(who, options, facts, lead, context, context_facts, subject),
                                        90, self._deadline, json_reply=True)
            if error:
                why, late = error, error.startswith("it took longer")
            else:
                pick, line = read_choice(text, len(options))
                if pick is None:
                    why = "it did not name a move on the slate"
            if not forced:
                self._choices.add(self._model, pick is not None, pick is not None and options[pick]["strongest"], late, ms)
        else:
            why = self._why_not()
        if forced:
            pick, why = None, "there was only one move on the slate"

        by_pick = "model" if pick is not None else "rules"
        if pick is None:
            pick = fallback
        chosen = options[pick]
        moment = "won" if chosen["moment"] == "mate" else chosen["moment"]

        # The line. A move that takes, checks or mates is worth a remark of its own, and the bank's book has one,
        # unless that is what the model was asked to talk about. On any other move the model's line stands,
        # if it passes the checks.
        line, by_say = tidy(line), "model"
        if line and moment not in (about, "quiet", "castle", "promo"):
            line = ""
        echo = [] if about == "quiet" else [subject]
        if not line or not usable(line, about, about_facts, list(self._said) + echo, lead) or not true_to_move(line, chosen["san"]):
            if line:
                logger.info(f"The model's line was not used: {line!r}")
            target = (about, about_facts) if moment == "quiet" else (moment, chosen["facts"])
            line, by_say = built_in_line(who, *target, avoid=self._said), "builtin"
        self._said.append(line)
        return {"ok": True, "pick": pick, "say": line, "by": {"pick": by_pick, "say": by_say},
                "ms": ms, "model": self._model if asked else "", "why": why}

    def say(self, data: dict) -> dict:
        """A moment outside their turn: the start of a game, coming back to one, or its end."""
        who, moment = data.get("who"), data.get("moment")
        if who not in OPPONENTS or moment not in MOMENTS:
            return {"ok": False, "error": "Unknown moment."}
        facts = clean_vars(data.get("facts"))
        self._new_game(str(data.get("game") or "")[:64])
        line, by = "", "builtin"
        if moment in ASK_THE_MODEL and self._usable():
            thought = describe(moment, facts)
            parts = ["Your thought: " + thought]
            if moment not in ENDINGS:
                parts.append("Also in your mind: " + self._album.score_sentence(who))
            parts.append("Your remark to the player:")
            deadline = self._deadline if moment in ENDINGS else min(self._deadline, SAY_DEADLINE_SECONDS)
            text, _, error = self._ask([("system", persona(who) + SAY_RULES), ("user", "\n".join(parts))], 60, deadline)
            line = "" if error else tidy(text)
            lead = None if moment in ENDINGS else self._album.lead(who)
            if line and usable(line, moment, facts, list(self._said) + [thought], lead):
                by = "model"
            else:
                if line:
                    logger.info(f"The model's line was not used: {line!r}")
                line = ""
        if not line:
            line = built_in_line(who, moment, facts, avoid=self._said)
        self._said.append(line)
        return {"ok": True, "say": line, "by": by}

    def chat(self, data: dict) -> dict:
        """The player called something across the pond. Only a model can answer."""
        who = data.get("who")
        message = " ".join(str(data.get("message") or "").split())[:300]
        if who not in OPPONENTS or not message:
            return {"ok": False, "error": "Nothing to say."}
        name = OPPONENTS[who]["name"]
        if not self._prefs.get("model"):
            return {"ok": False, "error": f"{name} can only answer when a model writes the words. Turn the model on first."}
        if not self._usable():
            return {"ok": False, "error": f"{name} cannot answer just now: {self._why_not()}."}
        with self._lock:
            if self._chatting:
                return {"ok": False, "error": f"{name} is still answering."}
            self._chatting = True
        try:
            facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}
            lead = _lead(facts)
            standing = _standing(name, facts, lead)
            said = [("system", persona(who) + CHAT_RULES + f"\nHow the game stands right now: {standing}\n")]
            for theirs, own in self._history[-HISTORY_TURNS:]:
                said += [("user", theirs), ("assistant", own)]
            said.append(("user", message))
            text, _, error = self._ask(said, 80, CHAT_DEADLINE_SECONDS)
            if error:
                return {"ok": False, "error": f"{name} did not answer: {error}. Try again in a moment."}
            reply, by = tidy(text, 170), "model"
            if not fair(reply, lead) or facts.get("taken") == 0 and says_taking(reply):
                # What it wrote cannot be said: it was rude, or had the game the wrong way round. They wave the question off.
                logger.info(f"The model's answer was not used: {reply!r}")
                reply, by = built_in_line(who, "shrug", clean_vars(None), avoid=self._said), "builtin"
            else:
                self._history = (self._history + [(message, reply)])[-HISTORY_TURNS:]
            self._said.append(reply)
            return {"ok": True, "say": reply, "by": by}
        finally:
            with self._lock:
                self._chatting = False

    def name_game(self, game: dict, taken: list) -> str:
        """A name for a finished game, from how it went. '' when the model has none to give."""
        if not self._usable():
            return ""
        theme = random.choice(NAME_THEMES)
        mood = NAME_MOODS[game["result"]]
        plies = len(game["moves"])
        pace = "short and sharp" if plies < 50 else "long and slow" if plies > 110 else "of middling length"
        asked = (f"Name a game that was {pace}. Give it a {mood} name of two to four plain words, to do with {theme}.")
        if taken:
            asked += "\nThese names are taken: " + ", ".join(taken[-40:]) + "."
        text, _, error = self._ask([("system", NAME_RULES), ("user", asked)], 24, NAME_DEADLINE_SECONDS, json_reply=True)
        if error:
            return ""
        try:
            data = json.loads(text)
        except ValueError:
            return ""
        return str(data.get("name") or "") if isinstance(data, dict) else ""

    # ------------------------------------------------------------------ the model

    def _small_talk(self, who: str, lead) -> str:
        """A subject for a quiet turn: who has more left on the ice now and then, otherwise something from their own bank."""
        subjects = list(SMALL_TALK[who])
        if lead == "me":
            subjects += [AHEAD] * 3
        elif lead == "you":
            subjects += [BEHIND] * 3
        fresh = [subject for subject in subjects if subject not in self._topics]
        subject = random.choice(fresh or subjects)
        self._topics.append(subject)
        return subject

    def _choice_messages(self, who: str, options: list, facts: dict, lead, context: str, context_facts: dict, subject: str) -> list:
        lines = [f"It is move {_whole(facts, 'move', 400) or 1} of the game. " + _material(facts, lead)]
        if context == "lost":
            lines.append(f"The player has just taken your {context_facts['piece'] or 'piece'}.")
        elif context == "checked":
            lines.append("The player has just put your king in check.")
        lines.append("")
        lines.append("The moves the rules allow you:")
        for letter, option in zip(LETTERS, options):
            lines.append(f"{letter}. {option['san']} - {option['note']}")
        lines.append("")
        lines.append("Choose the move that suits your temper.")
        lines.append(f"The subject for your line, as your own thought: {subject}")
        return [("system", persona(who) + CHOICE_RULES), ("user", "\n".join(lines))]

    def _ask(self, messages: list, max_tokens: int, deadline: float, json_reply: bool = False):
        """Ask the model and wait no longer than the deadline. Returns (text, milliseconds, error)."""
        model, done, box = self._model, threading.Event(), {}
        started = self._clock()

        def work():
            try:
                box["text"] = self._ollama.chat(model, messages, max_tokens, json_reply=json_reply,
                                                timeout=max(20.0, deadline * 4))
            except Exception as e:
                box["error"] = str(e) or "No answer."
                logger.warning(f"The model did not answer: {box['error']}")
                self._model_failed(_friendly(box["error"]))      # before anyone waiting is let go, so they see it
            finally:
                with self._lock:
                    self._busy -= 1
                done.set()
            if box.get("late") and "error" not in box:
                logger.info("The model answered after the deadline; its answer was not used.")
                self._failed_at = self._clock() - RETRY_SECONDS + RETRY_AFTER_LATE_SECONDS   # slow, not gone: try again sooner

        with self._lock:
            self._busy += 1
        threading.Thread(target=work, daemon=True).start()
        in_time = done.wait(deadline)
        ms = int((self._clock() - started) * 1000)
        if not in_time:
            box["late"] = True
            self._model_failed(f"The model took longer than {deadline:g} seconds, so the pond's own rules stepped in. "
                               "It will be tried again shortly.")
            return "", ms, f"it took longer than {deadline:g} seconds"
        if "error" in box:
            return "", ms, "it could not be reached"
        if not str(box.get("text") or "").strip():
            self._model_failed("The model sent nothing back.")
            return "", ms, "it sent nothing back"
        self._model_answered()
        return box["text"], ms, ""

    def _wake(self):
        with self._lock:
            if self._waking:
                return
            self._waking = True
        threading.Thread(target=self._wake_now, daemon=True).start()

    def _wake_now(self):
        try:
            self._set_status("starting")
            try:
                self._models = self._ollama.models()
            except Exception as e:
                self._models, self._model = [], ""
                self._failed_at = self._clock()
                self._set_status("unreachable", _friendly(e))
                return
            self._model = pick_model(self._models, self._prefs.get("model_name"))
            if not self._model:
                self._set_status("none", "Ollama has no chat model installed. Pull one, for example: ollama pull gemma3:4b")
                return
            # A local model takes seconds to load the first time. Load it now, not on the opponent's first turn.
            try:
                self._ollama.chat(self._model, [("user", "Hi")], 1, timeout=120.0)
            except Exception as e:
                self._failed_at = self._clock()
                self._set_status("unreachable", _friendly(e))
                return
            self._set_status("ready")
        except Exception as e:
            logger.error(f"The model could not be set up: {e}", exc_info=True)
            self._set_status("error", _friendly(e))
        finally:
            with self._lock:
                self._waking = False

    def _usable(self) -> bool:
        if not self._prefs.get("model") or not self._model or self._busy > 0:
            return False
        return self._status == "ready" or (self._status == "unreachable" and self._clock() - self._failed_at >= RETRY_SECONDS)

    def _why_not(self) -> str:
        if not self._prefs.get("model"):
            return "the model is turned off"
        if self._status == "starting":
            return "the model is still waking up"
        if self._busy > 0:
            return "the model is still busy with an earlier question"
        return _lower_first(self._detail) or "the model cannot be reached right now"

    def _new_game(self, game: str):
        if game != self._game:
            self._game = game
            self._topics.clear()
            self._said.clear()
            self._history = []

    def _model_answered(self):
        if self._status == "unreachable":
            self._set_status("ready")

    def _model_failed(self, detail: str):
        self._failed_at = self._clock()
        if self._status in ("ready", "unreachable"):
            self._set_status("unreachable", detail)

    def _set_status(self, status: str, detail: str = ""):
        changed = (status, detail) != (self._status, self._detail)
        self._status, self._detail = status, detail
        if changed:
            self._send("voice", self.public())


def _whole(facts: dict, key: str, most: int) -> int:
    """A whole number the page sent, or 0 when it is not one or is out of range."""
    value = facts.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) and -most <= value <= most else 0


def _lead(facts: dict):
    """Who has clearly more left on the ice: "me" (the opponent), "you" (the player) or "even". The page sends the
    difference in hundredths of a pawn, counted for the opponent."""
    lead = facts.get("lead")
    if not isinstance(lead, int) or isinstance(lead, bool) or abs(lead) > 5000:
        return None
    return "me" if lead >= CLEAR_LEAD else "you" if lead <= -CLEAR_LEAD else "even"


def _material(facts: dict, lead) -> str:
    """Who has more left on the ice, told to the model as plainly as possible."""
    if lead is None:
        return ""
    pawns = round(abs(_whole(facts, "lead", 5000)) / 100)
    if lead == "even":
        return "You and the player have about the same left on the ice."
    return (f"You have more left on the ice than the player, by about {pawns} pawns' worth." if lead == "me"
            else f"The player has more left on the ice than you, by about {pawns} pawns' worth.")


def _standing(name: str, facts: dict, lead) -> str:
    """How the game stands, by name so that nobody's "you" can be mistaken. For answering the player."""
    parts = [f"It is move {_whole(facts, 'move', 400) or 1}."]
    if facts.get("taken") == 0:
        parts.append("Nothing has been taken yet: every piece is still on the ice.")
    if lead == "me":
        parts.append(f"{name} has more pieces left on the ice than the player. So {name} is ahead.")
    elif lead == "you":
        parts.append(f"The player has more pieces left on the ice than {name}. So the player is ahead.")
    elif lead == "even":
        parts.append("Both sides have about the same left on the ice. So the game is close.")
    return " ".join(parts)


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:].rstrip(".") if text else ""


def _friendly(error) -> str:
    text = " ".join(str(error).split())
    if "11434" in text or "refused" in text.lower() and "ollama refused" not in text.lower() or "timed out" in text.lower():
        return "Ollama is not answering. Start Ollama, then turn the model on again."
    if "not found" in text.lower():
        return "Ollama does not have that model any more. Pick another one."
    return text[:200]
