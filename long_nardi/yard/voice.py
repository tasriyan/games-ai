"""
The neighbour's choice and the neighbour's words.

The rules live in the page. For each of the neighbour's turns the page works out every legal move,
keeps the few that suit this neighbour, and sends them here. A small local model is asked to pick one
and to say a line. If it answers in time with one of the moves it was shown, that move is played.
Otherwise the move the page's own rules preferred is played, and a built-in line is said. Either
way the neighbour never plays a move the rules did not offer, and never keeps the player waiting.
"""
import collections
import json
import logging
import random
import re
import threading
import time

from long_nardi.yard.lines import (
    AHEAD, ASK_THE_MODEL, BEHIND, ENDINGS, MOMENTS, NEIGHBOURS, SMALL_TALK, YARD, built_in_line, clean_vars, describe, fair, tidy,
    usable)
from long_nardi.yard.model import minesweeper_model, pick_model

logger = logging.getLogger(__name__)

RETRY_SECONDS = 20.0          # after a failed call, how long before the model is tried again
RETRY_AFTER_LATE_SECONDS = 5.0  # after a call that did answer, only too late
SAY_DEADLINE_SECONDS = 2.5    # a line outside her turn
CHAT_DEADLINE_SECONDS = 9.0   # the player asked, so they will wait a little
NAME_DEADLINE_SECONDS = 4.0
MAX_OPTIONS = 6
HISTORY_TURNS = 4
LETTERS = "ABCDEF"

CHOICE_RULES = (
    "The rules of the game have already worked out which moves you may play. You do two things: you choose one of "
    "them by its letter, and you say one line to the player.\n"
    "Reply with JSON only, with two keys: \"move\", the letter of the move you choose, and \"say\", your line.\n"
    "Your line:\n"
    "- At most 14 words, in your own voice. You are talking to the player: say \"you\", never \"the player\".\n"
    "- It is table talk on the subject you are given, put in your own words. The subject is written as your own "
    "thought: in it \"I\" is you and \"you\" is the player. Keep who did what exactly as it says.\n"
    "- It never describes the move you chose.\n"
    "- Plain words only: no emojis, no stage directions, no letters of moves, no roof numbers.\n")

SAY_RULES = (
    "You will be given one thought of your own about what just happened. In it \"I\" is you and \"you\" is the player. "
    "Say it to the player as ONE short remark in your own voice.\n"
    "Rules:\n"
    "- At most 14 words. One or two short sentences.\n"
    "- Keep who did what exactly as the thought says. If I won, I won; if you won, you won.\n"
    "- Only the words you speak: no quotation marks, no emojis, no actions, no name label.\n"
    "- Add nothing you were not told. Do not invent moves or scores.\n")

CHAT_RULES = (
    "The player speaks to you across the yard while you play. Answer what they said, in your own voice: "
    "you are \"I\", and the player is \"you\".\n"
    "Rules:\n"
    "- At most 20 words. One or two short sentences.\n"
    "- Plain text only: no quotation marks, no emojis, no stage directions, no name label.\n"
    "- If they ask about the game, use only what you were told about it. Never tell them which move to play.\n")

NAME_RULES = (
    "You name pigeons in an old courtyard. A name is one or two plain English words. Never a person's name, "
    "never a number. Reply with JSON only: {\"name\": \"the name\"}")

# What a bird is named after depends on whose game it hatched from, how the game went, and the roll that opened it.
NAME_THEMES = {
    "tamar": ["the kitchen", "the laundry", "sweets and pastry", "sewing", "the tea table", "the pantry"],
    "rashid": ["the street", "the market", "bicycles", "the weather", "racing", "the railway"],
    "ashot": ["books and paper", "fruit and the garden", "old instruments", "the night sky", "the schoolroom", "clocks"],
}
NAME_MOODS = {(True, True): "proud", (True, False): "cheerful", (False, False): "modest", (False, True): "sorry-looking"}
NAME_LETTERS = "ABCDFGHLMNPRST"


def persona(who: str) -> str:
    return NEIGHBOURS[who]["persona"] + "\n" + YARD + "\n\n"


def clean_options(given) -> list:
    """The moves the page offers, each as {moves, notes, moment, facts}. Empty when they do not hold together."""
    if not isinstance(given, list) or not 1 <= len(given) <= MAX_OPTIONS:
        return []
    options = []
    for item in given:
        if not isinstance(item, dict):
            return []
        moves, notes, moment = item.get("moves"), item.get("notes"), item.get("moment")
        if not isinstance(moves, str) or not isinstance(notes, str) or moment not in MOMENTS:
            return []
        options.append({"moves": " ".join(moves.split())[:80], "notes": " ".join(notes.split())[:220],
                        "moment": moment, "facts": clean_vars(item)})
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


class YardVoice:
    def __init__(self, prefs, loft, send, ollama, settings_file: str = "", deadline: float = 4.0, clock=time.monotonic):
        """send(event_name, data) delivers something to every open page."""
        self._prefs = prefs
        self._loft = loft
        self._send = send
        self._ollama = ollama
        self._settings_file = settings_file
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
        """The neighbour's turn: which of the offered moves is played, and what is said with it."""
        who = data.get("who")
        options = clean_options(data.get("options"))
        fallback = data.get("fallback")
        if who not in NEIGHBOURS or not options:
            return {"ok": False, "error": "Those are not moves."}
        if not isinstance(fallback, int) or isinstance(fallback, bool) or not 0 <= fallback < len(options):
            fallback = 0
        self._new_game(str(data.get("game") or "")[:64])

        # What her line is to be about. When every move on offer leads to the same moment, that moment;
        # otherwise it is a quiet turn and she is handed a subject for small talk.
        moments = {option["moment"] for option in options}
        about = moments.pop() if len(moments) == 1 else "quiet"
        facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}
        subject = (self._small_talk(who, _whole(facts, "pips", 400), _whole(facts, "yourPips", 400)) if about == "quiet"
                   else describe(about, options[0]["facts"]))

        # With one move to make there is nothing to choose, but she still has something to say about it.
        # With no move at all (the only "option" is to pass) the yard's book speaks.
        can_move = not (len(options) == 1 and options[0]["moment"] == "stuck")

        pick, line, why, ms = None, "", "", 0
        if can_move and self._usable():
            text, ms, error = self._ask(self._choice_messages(who, options, data, subject), 90, self._deadline, json_reply=True)
            if error:
                why = error
            else:
                pick, line = read_choice(text, len(options))
                if pick is None:
                    why = "it did not name one of the moves"
        elif can_move:
            why = self._why_not()

        by_pick = "model" if pick is not None else "rules"
        if pick is None:
            pick = fallback
        chosen = options[pick]
        line = tidy(line)
        by_say = "model"
        if line and chosen["moment"] not in (about, "quiet", "head"):
            line = ""    # the move she chose is worth a remark of its own, and the yard's book has one
        # A subject for small talk is written in her own voice, so she may lean on it. What happened in the
        # game is told to her as a plain report, and a line that only repeats the report is no line at all.
        echo = [] if about == "quiet" else [subject]
        lead = _race(_whole(facts, "pips", 400), _whole(facts, "yourPips", 400))
        if not line or not usable(line, about, chosen["facts"], list(self._said) + echo, lead):
            if line:
                logger.info(f"The model's line was not used: {line!r}")
            line, by_say = built_in_line(who, chosen["moment"], chosen["facts"], avoid=self._said), "builtin"
        self._said.append(line)
        return {"ok": True, "pick": pick, "say": line, "by": {"pick": by_pick, "say": by_say},
                "ms": ms, "model": self._model if by_pick == "model" else "", "why": why}

    def say(self, data: dict) -> dict:
        """A moment outside her turn: the start of a game, coming back to one, or its end."""
        who, moment = data.get("who"), data.get("moment")
        if who not in NEIGHBOURS or moment not in MOMENTS:
            return {"ok": False, "error": "Unknown moment."}
        facts = clean_vars(data.get("facts"))
        self._new_game(str(data.get("game") or "")[:64])
        line, by = "", "builtin"
        if moment in ASK_THE_MODEL and self._usable():
            thought = describe(moment, facts)
            parts = ["Your thought: " + thought]
            if moment not in ENDINGS:
                parts.append("Also in your mind: " + self._loft.score_sentence(who))
            parts.append("Your remark to the player:")
            deadline = self._deadline if moment in ENDINGS else min(self._deadline, SAY_DEADLINE_SECONDS)
            text, _, error = self._ask([("system", persona(who) + SAY_RULES), ("user", "\n".join(parts))], 60, deadline)
            line = "" if error else tidy(text)
            lead = None if moment in ENDINGS else self._loft.lead(who)
            if line and usable(line, moment, facts, list(self._said) + [thought], lead):
                by = "model"
            else:
                line = ""
        if not line:
            line = built_in_line(who, moment, facts, avoid=self._said)
        self._said.append(line)
        return {"ok": True, "say": line, "by": by}

    def chat(self, data: dict) -> dict:
        """The player said something across the yard. Only a model can answer."""
        who = data.get("who")
        message = " ".join(str(data.get("message") or "").split())[:300]
        if who not in NEIGHBOURS or not message:
            return {"ok": False, "error": "Nothing to say."}
        name = NEIGHBOURS[who]["name"]
        if not self._prefs.get("model"):
            return {"ok": False, "error": f"{name} can only answer when a model writes the words. Turn the model on first."}
        if not self._usable():
            return {"ok": False, "error": self._why_not()}
        with self._lock:
            if self._chatting:
                return {"ok": False, "error": f"{name} is still answering."}
            self._chatting = True
        try:
            standing, lead = _standing(name, data.get("facts"))
            said = [("system", persona(who) + CHAT_RULES + (f"\nHow the game stands right now: {standing}\n" if standing else ""))]
            for theirs, hers in self._history[-HISTORY_TURNS:]:
                said += [("user", theirs), ("assistant", hers)]
            said.append(("user", message))
            text, _, error = self._ask(said, 80, CHAT_DEADLINE_SECONDS)
            if error:
                return {"ok": False, "error": f"{name} did not answer: {error}. Try again in a moment."}
            reply, by = tidy(text, 170), "model"
            if not fair(reply, lead):
                # What it wrote cannot be said: it was rude, or had the race the wrong way round. She waves the question off.
                logger.info(f"The model's answer was not used: {reply!r}")
                reply, by = built_in_line(who, "shrug", clean_vars(None), avoid=self._said), "builtin"
            else:
                self._history = (self._history + [(message, reply)])[-HISTORY_TURNS:]
            self._said.append(reply)
            return {"ok": True, "say": reply, "by": by}
        finally:
            with self._lock:
                self._chatting = False

    def name_bird(self, bird: dict, taken: list) -> str:
        """A name for a newly hatched bird, from three facts about its game. '' when the model has none to give."""
        if not self._usable():
            return ""
        theme = random.choice(NAME_THEMES[bird["who"]])                      # whose game it was
        mood = NAME_MOODS[(bird["won"], bird["mars"])]                       # how the game went
        letters = sorted({c for c in bird["roll"].upper() if c in NAME_LETTERS}) or list(NAME_LETTERS)
        letter = random.choice(letters)                                      # a letter from the roll that opened it
        asked = (f"Name a pigeon. Give it a {mood} name taken from {theme}, beginning with the letter {letter}. "
                 "One or two plain words.")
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

    def _small_talk(self, who: str, pips: int, your_pips: int) -> str:
        """A subject for a quiet turn: how the race stands now and then, otherwise something from her own table."""
        subjects = list(SMALL_TALK[who])
        if pips and your_pips and pips <= your_pips - 15:
            subjects += [AHEAD] * 3
        elif pips and your_pips and your_pips <= pips - 15:
            subjects += [BEHIND] * 3
        fresh = [subject for subject in subjects if subject not in self._topics]
        subject = random.choice(fresh or subjects)
        self._topics.append(subject)
        return subject

    def _choice_messages(self, who: str, options: list, data: dict, subject: str) -> list:
        facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}

        def whole(key, most):
            return _whole(facts, key, most)

        roll = data.get("roll") if isinstance(data.get("roll"), list) else []
        dice = [d for d in roll if isinstance(d, int) and not isinstance(d, bool) and 1 <= d <= 6][:2]
        lines = []
        if len(dice) == 2:
            lines.append(f"You rolled {dice[0]} and {dice[1]}.")
        lines.append(f"To bring every bird home you still need {whole('pips', 400)} steps; the player needs {whole('yourPips', 400)}.")
        lines.append(f"Birds still in your loft: {whole('loft', 15)}. Birds of yours in the pigeonholes: {whole('home', 15)}. "
                     f"Birds of the player's in the pigeonholes: {whole('yourHome', 15)}.")
        if facts.get("youStuck") is True:
            lines.append("On their last roll the player could not move a single bird.")
        lines.append("")
        lines.append("The moves the rules allow you:")
        for letter, option in zip(LETTERS, options):
            lines.append(f"{letter}. {option['moves']} - {option['notes']}")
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
            self._model_failed(f"The model took longer than {deadline:g} seconds, so the yard's own rules stepped in. "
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
            self._model = pick_model(self._models, self._prefs.get("model_name"), minesweeper_model(self._settings_file))
            if not self._model:
                self._set_status("none", "Ollama has no chat model installed. Pull one, for example: ollama pull qwen3:8b")
                return
            # A local model takes seconds to load the first time. Load it now, not on the neighbour's first turn.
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
        return self._detail or "the model cannot be reached right now"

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
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= most else 0


def _race(pips: int, your_pips: int):
    """Who is clearly ahead in the race home: "me" (the neighbour), "you" (the player), or None when it is close or not known."""
    if not pips or not your_pips or abs(pips - your_pips) < 8:
        return None
    return "me" if pips < your_pips else "you"


def _standing(name: str, facts):
    """How the game stands, by name so that nobody's "you" can be mistaken, and who is ahead. For answering the player."""
    if not isinstance(facts, dict):
        return "", None
    parts = []
    home, your_home = _whole(facts, "home", 15), _whole(facts, "yourHome", 15)
    parts.append(f"{name} has {home} birds in the pigeonholes; the player has {your_home}.")
    pips, your_pips = _whole(facts, "pips", 400), _whole(facts, "yourPips", 400)
    lead = _race(pips, your_pips)
    if pips and your_pips:
        parts.append(f"{name} needs {pips} more steps to bring every bird home; the player needs {your_pips}.")
        parts.append(f"So {name} is ahead in the race." if lead == "me" else "So the player is ahead in the race." if lead == "you"
                     else "So the race is close.")
    wall, your_wall = _whole(facts, "wall", 24), _whole(facts, "yourWall", 24)
    if wall >= 3:
        parts.append(f"{name} holds a wall of {wall} roofs.")
    if your_wall >= 3:
        parts.append(f"The player holds a wall of {your_wall} roofs.")
    return " ".join(parts), lead


def _friendly(error) -> str:
    text = " ".join(str(error).split())
    if "11434" in text or "refused" in text.lower() and "ollama refused" not in text.lower() or "timed out" in text.lower():
        return "Ollama is not answering. Start Ollama, then turn the model on again."
    if "not found" in text.lower():
        return "Ollama does not have that model any more. Pick another one."
    return text[:200]
