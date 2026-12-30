"""
The keeper himself: what is asked of a small local model, and what happens when it doesn't answer.

He does four things with a model's help. Before the visitor comes in he picks whom to blame, from three the rules offer. He says
his answers in his own words, grumbles when something is touched, and answers small talk without helping. The part that talks is
told one answer at a time and never whether it is true, so there is nothing it could give away.

Everything he is likely to need is asked for beforehand, one question to the model at a time, and whatever the visitor is waiting
for goes to the front of the queue. What comes back has to pass the checks in lines.py. When it doesn't, or when it takes too
long, he says a line that was written for him, and nobody waits longer than the deadline.
"""
import itertools
import json
import logging
import random
import re
import threading
import time

from three_lies.house import ears, lines
from three_lies.house.model import pick_model
from three_lies.house.nights import GUESTS, SIGNS, places

logger = logging.getLogger(__name__)

RETRY_SECONDS = 20.0        # after a failed call, how long before Ollama is tried again
CHAT_SECONDS = 7.0          # small talk is worth a little wait, but not a long one
READ_SECONDS = 4.0
TRIES = 2                   # how often a line may be asked for before the written one is said

WHO = ("You are the keeper of a small house on stilts, far out on the sand, where the tide goes out and comes back. You are old, dry "
       "and scrupulously polite, and you would like this visitor to leave. You are upstairs behind a locked round door, and you talk "
       "to the visitor in the room below through a brass pipe.\n")
_TWO = ("\"remark\": one more short sentence, {how}\n"
        "- Plain spoken English, at most 12 words in each. No emojis, no stage directions, no quotation marks.\n"
        "- Call them my guest, or they. Never he or she, never a name.\n"
        "- The remark states nothing that could be checked: no other time, colour, drink, seat or person.\n"
        "- You can't see the visitor and don't know who it is: call them nothing but you.\n")
VOICE = WHO + ("The visitor asks about a guest who came to see you today. You will be told what your answer is, and the first words of both sentences.\n"
               "Reply with JSON only, with two keys, in this order:\n"
               "\"answer\": the answer, spoken, in one short sentence. It must contain the key word exactly as written.\n"
               + _TWO.format(how="a dry and polite remark that shows what sort of man you are.") + "- Never say whether the answer is true.\n")
RIGHT = WHO + ("The visitor asked about a guest who came to see you today. You lied, and the visitor has just proved it. By your own house rules you must now give the true answer. You will be told the first words of both sentences.\n"
               "Reply with JSON only, with two keys, in this order:\n"
               "\"answer\": the true answer, spoken, in one short sentence. It must contain the key word exactly as written.\n"
               + _TWO.format(how="with bad grace: a dry and polite remark that shows how you take being found out."))
_ONE = ("Reply with JSON only, with one key: \"say\", your line.\n"
        "- Plain spoken English, one or two short sentences, at most 20 words in all.\n"
        "- No emojis, no stage directions, no quotation marks.\n"
        "- You can't see the visitor and don't know who it is: call them nothing but you.\n")
ASIDE = WHO + ("You can hear the visitor moving about below. They have just touched something. Say one line down the pipe about it. You will be told its first words.\n" + _ONE +
               "- Grumble, tease or give an opinion about the thing itself. State no fact the visitor could check.\n"
               "- Mention no guest, no other person, no time and no colour.\n"
               "- Don't say how old the thing is or how long it has been there.\n")
CHAT = WHO + ("The visitor has just called something up the pipe. Say one line back: take up what they said, politely, and be no help at all. You will be told its first words.\n" + _ONE +
              "- Speak about what the visitor just said. Give an opinion on it, a complaint, or a question of your own.\n"
              "- Never say yes or no, and don't say anything about who or what is upstairs.\n"
              "- Mention no guest, no other person, no time, no colour, no drink and no seat.\n")
BLAME = WHO + ("Your guest is upstairs with you. The visitor is trying to work out who it is, and may ask you anything but the name. You can lie three times "
               "tonight. Before they start, choose somebody else to pass your guest off as: every lie you tell will point to that person.\n"
               "You will get three people, by letter, and how many things in the room below would give you away. Choose one where few things give you away.\n"
               "Reply with JSON only, with one key: \"blame\", the letter you choose.\n")
READ = ("A visitor is questioning an old keeper about a guest who came to see him today. Sort what the visitor said by what it asks about.\n"
        "A. when the guest came\nB. what colour the guest's coat is\nC. what the guest takes in their tea\nD. where the guest sat\n"
        "E. anything else: the guest's name, small talk, the keeper himself, the house, or not a question about A to D\n"
        "Reply with JSON only, with one key: \"about\", the letter.\n")
SAY = {"hour": "my guest came at {}", "coat": "my guest's coat is {}", "tea": "my guest takes {} in their tea", "seat": "my guest sat {}"}

# The first words of what he says. Left to itself a small model begins every line the same way, and then it goes on the same way too.
# So the beginnings are dealt out here, each of them once before one comes back, and {} is the key word.
ANSWER = {"hour": ["My guest came", "They came", "It was {}"], "coat": ["My guest's coat", "Their coat", "It is {}"],
          "tea": ["My guest takes", "They take", "They like"], "seat": ["My guest sat", "They sat", "They took their tea"]}
ADMIT = {"hour": ["Very well, they came", "All right, my guest came", "It was {}"], "coat": ["Very well, their coat", "All right, my guest's coat", "It is {}"],
         "tea": ["Very well, they take", "All right, my guest takes", "They do take"], "seat": ["Very well, they sat", "All right, my guest sat", "They did sit"]}
REMARK = ["I", "You", "One", "Most people", "It is", "I would", "If you", "Not that", "I have", "Few people", "There is", "Some people"]
EXCUSE = ["I", "You", "I must", "How", "I had", "It is", "Do", "I suppose", "One", "There", "I hope", "My"]
GRUMBLE = ["Kindly", "I", "You", "Do", "If you", "It", "My", "Careful", "One", "There is", "Not everybody", "Please", "Whatever you", "I would", "Even", "You will", "Some people", "Oh"]
TALK = ["I", "You", "One", "How", "I am afraid", "If", "Most people", "That is", "I have", "People", "What a", "My", "It is", "I would", "Perhaps"]

AGAINST = {n: f"{things} would give you away" for n, things in enumerate(("nothing", "one thing", "two things", "three things"))}      # "speaks against it" was read the wrong way round by gemma3:4b

# What a thing is called to the model, which doesn't know what is out of place tonight, and the words it had better not use about it.
THINGS = {
    "coats": ("the coats on the hooks", ["wet", "dry", "drip", "dripping", "raincoat"]), "basin": ("the basin on the floor under the coat hooks", ["water", "ice", "empty", "full", "wet", "drip", "dripping"]),
    "clock": ("the clock", ["time", "fast", "slow", "stopped", "late", "early"]), "almanac": ("the almanac on the wall", ["sand", "today", "numbered", "numbers", "blank", "order"]),
    "jug": ("the jug on the window sill", ["spider", "empty", "full", "dust", "dusty"]), "sill": ("the bowl and the jar on the window sill", ["fresh", "wax"]),
    "window": ("the window, and is looking out to sea", ["light", "night", "day", "sky", "rain", "storm", "storms", "snow", "ice", "cold", "clear"]), "chair": ("one of your two chairs", ["leg", "legs", "wobbly", "wobbles", "wet", "pail", "warm"]),
    "seat": ("one of your two chairs", ["wet", "snow", "cold", "warm"]), "cards": ("the dish of calling cards on the table", ["name", "names"]), "stove": ("the stove", ["cold", "chilly", "out"]), "cat": ("the cat", []),
    "door": ("your round door", ["lamp", "light", "glow", "bright"]), "ladder": ("the ladder that goes up to your door", ["cup"]), "gauge": ("the tide gauge on the wall", ["nothing", "stopped", "gone"]),
    "plate": ("the brass plate with your house rules", ["rule"]), "pipe": ("the mouth of your voice pipe, and is breathing into it", []), "lamp": ("the lamp over the table", ["lit", "dark", "off", "out", "turn"]),
}
OWN = {"stove": ["stove"], "window": ["window"], "ladder": ["ladder"], "sill": ["sill", "window"], "jug": ["sill", "window"]}      # words that would sound like an answer, but not about the thing itself
DOUBT = ["wrong", "broken", "real", "fake", "false", "mistaken", "seem", "seems", "belong", "belongs", "trust", "trusted", "work", "works", "working"]       # what is in the room can be relied on, and he mustn't talk anybody out of that
HINTS = ["key", "keys", "drawer", "drawers", "cupboard", "shelf", "hidden", "hide", "hides", "hiding", "behind", "beneath", "inside", "closely", "closer", "clue", "clues", "secret", "secrets"]     # nobody should go looking for a drawer that isn't there
QUIET = ["upstairs", "no one", "nobody", "alone", "light", *DOUBT[:6]]                  # somebody is up there, and he doesn't get to deny it in passing


def spoken(sign: str, value: str) -> str:
    return SAY[sign].format(SIGNS[sign]["values"][value] if sign == "seat" else value)


def read_json(text) -> dict:
    """What a model sent, as a dict, however it was wrapped. {} when there is nothing to be made of it."""
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        found = re.search(r"\{.*\}", str(text or ""), re.DOTALL)
        try:
            data = json.loads(found.group(0)) if found else {}
        except ValueError:
            data = {}
    return data if isinstance(data, dict) else {}


def letter(value, allowed: str) -> str:
    found = str(value if isinstance(value, str) else "").strip().upper()[:1]
    return found if found and found in allowed else ""


class _Deck:
    """Deals out its cards in any order, and each of them once before one comes back."""

    def __init__(self, cards, rng):
        self._cards, self._rng, self._left = list(cards), rng, []

    def deal(self) -> str:
        self._left = self._left or self._rng.sample(self._cards, len(self._cards))
        return self._left.pop()


class _Job:
    """
    Something to ask the model. use turns the reply into what is wanted, or gives nothing when it is no good. The question can be a
    function: then it is put together when it is asked, and put together anew when it has to be asked again.
    """

    def __init__(self, order, rank, messages, use, tokens, temperature=.9, tries=TRIES):
        self.order, self.rank, self.messages, self.use, self.tokens, self.temperature, self.tries = order, rank, messages, use, tokens, temperature, tries
        self.done, self.result = threading.Event(), None


class Keeper:
    def __init__(self, prefs, send, ollama, deadline: float = 5.0, clock=time.monotonic, rng=random):
        """send(event_name, data) delivers something to every open page."""
        self._prefs, self._send, self._ollama = prefs, send, ollama
        self._deadline, self._clock, self._rng = deadline, clock, rng
        self._status = "starting"   # none | starting | ready | unreachable | error
        self._detail, self._model, self._models = "", "", []
        self._waking, self._once_more, self._failed_at = False, False, -1e9
        self._more = threading.Condition()
        self._jobs, self._queue, self._order = {}, [], itertools.count()
        self._said = []             # what he has said tonight, so that he doesn't say it twice
        self._made = []             # what the model has said for him lately, also on other nights: he shouldn't fall into a habit
        self._heard = ""            # what the visitor called up the pipe before
        self._begin = {name: _Deck(cards, rng) for name, cards in (("remark", REMARK), ("excuse", EXCUSE), ("grumble", GRUMBLE), ("talk", TALK),
                                                                   *(((kind, s), cards[s]) for kind, cards in (("answer", ANSWER), ("admit", ADMIT)) for s in SIGNS))}
        self._closed = False
        threading.Thread(target=self._work, daemon=True).start()

    # ------------------------------------------------------------------ what the page can ask for

    def public(self) -> dict:
        wanted = bool(self._prefs.get("model"))
        return {"wanted": wanted, "status": self._status if wanted else "off", "detail": self._detail, "model": self._model, "models": list(self._models)}

    def start(self):
        """Find and load the model in the background, so that the window opens straight away."""
        if self._prefs.get("model"):
            self._wake()

    def set_wanted(self, wanted: bool) -> dict:
        self._prefs.update({"model": bool(wanted)})
        if wanted:
            self._wake()
        else:
            self._send("keeper", self.public())
        return self.public()

    def set_model(self, name: str) -> dict:
        self._prefs.update({"model_name": name})
        if self._prefs.get("model"):
            self._wake()
        return self.public()

    def close(self):
        with self._more:
            self._closed = True
            self._more.notify_all()

    # ------------------------------------------------------------------ before the visitor comes in

    def think_it_over(self, guest: str, offered: list):
        """He starts choosing whom to blame. offered: (guest, how many things speak against it), three of them."""
        self.forget()
        slate = "\n".join(f"{'ABC'[i]}. {GUESTS[g]['name']}: {AGAINST[n]}" for i, (g, n) in enumerate(offered))

        def use(data):
            chosen = letter(data.get("blame"), "ABC"[:len(offered)])
            return offered["ABC".index(chosen)][0] if chosen else None
        self._offered = list(offered)
        self._add("blame", 0, BLAME, f"Your guest is {GUESTS[guest]['name']}.\n\nYou could choose:\n{slate}", use, 30, .3)

    def whom_he_blames(self) -> tuple:
        """(guest, who decided it). Without a model it is one of those that the least speaks against."""
        chosen = self._take("blame", self._deadline)
        if chosen:
            return chosen, "model"
        least = min(n for _, n in self._offered)
        return self._rng.choice([g for g, n in self._offered if n == least]), "rules"

    def get_ready(self, night, heard=(), said=()):
        """The night begins: his four answers, what he says when a lie is proved, and some of his grumbling, all asked for beforehand."""
        self.forget()
        self._said = list(said)
        for i, s in enumerate(s for s in SIGNS if s not in night.said):
            self._prepare_answer(s, night.story(s), 1 + i / 10)
        for s in SIGNS:
            if s not in night.right:
                for thing in sorted(night.proofs(s)):
                    self._prepare_right(s, night.truth(s), night.story(s), thing)
        own = [t for t in places(night.number) if t not in heard and t not in lines.TONIGHT[night.number]]
        self._rng.shuffle(own)
        for thing in own:
            self._prepare_aside(thing)

    def forget(self):
        with self._more:
            for job in self._queue:
                job.done.set()
            self._jobs, self._queue = {}, []
        self._said, self._heard = [], ""

    def _prepare_answer(self, sign, value, rank):
        self._add(("first", sign), rank, VOICE, lambda: f"The visitor asks: \"{SIGNS[sign]['ask']}\"\nYour answer: {spoken(sign, value)}.\n{self._beginnings('answer', 'remark', sign, value)}",
                  self._answer(sign, value), 90)

    def _prepare_right(self, sign, value, was, thing):
        self._add(("right", sign, thing), 2, RIGHT, lambda: f"The visitor asked: \"{SIGNS[sign]['ask']}\" You said {was}. The visitor has shown you {THINGS[thing][0]}, and it proves you wrong.\n"
                  f"The true answer: {spoken(sign, value)}.\n{self._beginnings('admit', 'excuse', sign, value)}", self._answer(sign, value, was), 90)

    def _beginnings(self, first: str, more: str, sign: str, value: str) -> str:
        return (f"The answer begins with: {self._begin[(first, sign)].deal().format(value)}\nThe remark begins with: {self._begin[more].deal()}\n"
                f"The key word is {value}.\n")

    def _prepare_aside(self, thing):
        name, never = THINGS[thing]
        self._add(("aside", thing), 3, ASIDE, lambda: f"The visitor has just touched {name}.\nYour line begins with: {self._begin['grumble'].deal()}",
                  self._remark([*never, *DOUBT, *HINTS], OWN.get(thing, ())), 60, tries=TRIES + 1)

    def _answer(self, sign, value, was=""):
        def use(data):
            first, more = lines.tidy(data.get("answer")), lines.tidy(data.get("remark"))
            return self._good(f"{first} {more}", more, lines.answer_faults(first, more, sign, value, was, self._said))
        return use

    def _remark(self, never=(), may=()):
        def use(data):
            line = lines.tidy(data.get("say"))
            return self._good(line, line, lines.talk_faults(line, never, self._said, may))
        return use

    def _good(self, line: str, own: str, wrong: list):
        """The line, unless something is wrong with it. own: the part that is the model's own idea, which shouldn't sound like the last ones."""
        if not wrong and lines.worn(own, self._made):
            wrong = ["worn"]
        if not wrong and (word := lines.harps_on(own, self._made[-30:])):
            wrong = ["harps on " + word]
        if wrong:
            logger.info(f"Not used: {line} ({', '.join(wrong)})")
            return None
        self._made = (self._made + [own])[-80:]
        return line

    # ------------------------------------------------------------------ what he says

    def _says(self, line: str, by: str) -> tuple:
        self._said = (self._said + [line])[-60:]
        return line, by

    def written(self, options: list, **words) -> str:
        """One of the lines that were written for him, and not the one he said last time."""
        line = lines.pick(options, self._said)
        if words:
            self._said.append(line)                         # the way it is written, so that it is known again with other words in it
            line = line.format(**words)
        return self._says(line, "written")[0]

    def answers(self, sign: str, value: str) -> tuple:
        line = self._take(("first", sign), self._deadline)
        return self._says(line, "model") if line else (self.written(lines.FIRST[sign][value]), "written")

    def puts_right(self, sign: str, value: str, thing: str) -> tuple:
        line = self._take(("right", sign, thing), self._deadline)
        return self._says(line, "model") if line else (self.written(lines.RIGHT[sign][value]), "written")

    def grumbles(self, night: int, thing: str) -> tuple:
        """About a thing that was touched. He never keeps anybody waiting for that."""
        own = lines.TONIGHT[night].get(thing)
        if own:
            return self._says(own, "written")
        line = self._take(("aside", thing), 0)
        return self._says(line, "model") if line else (self.written(lines.ASIDES[thing]), "written")

    def hears(self, text: str) -> str:
        """Which of the four things the model thinks a typed question is about; "" for none of them, "?" when there is nobody to ask."""
        if not self._ready():
            return "?"
        self._add("read", -1, READ, f"The visitor said: \"{text}\"", lambda data: letter(data.get("about"), "ABCDE") or None, 20, .2, tries=1)
        found = self._take("read", READ_SECONDS)
        return ears.LETTERS[found] if found else "?"

    def chats(self, text: str) -> tuple:
        """Small talk. It costs nothing and gives nothing away."""
        if self._ready():
            # What he said himself isn't repeated to it: a small model would go on in the same tune until everything sounds alike.
            before = f"A moment ago the visitor said: \"{self._heard}\"\nNow the visitor says: " if self._heard else "The visitor says: "
            self._add("chat", -1, CHAT, lambda: f"{before}\"{text}\"\nYour line begins with: {self._begin['talk'].deal()}", self._remark([*QUIET, *HINTS]), 60)
            self._heard = text
            line = self._take("chat", CHAT_SECONDS)
            if line:
                return self._says(line, "model")
        return self.written(lines.SMALL), "written"

    # ------------------------------------------------------------------ the queue

    def _add(self, key, rank, system, user, use, tokens, temperature=.9, tries=TRIES):
        job = _Job(next(self._order), rank, [("system", system), ("user", user)], use, tokens, temperature, tries)
        with self._more:
            old = self._jobs.get(key)
            if old in self._queue:
                self._queue.remove(old)
            self._jobs[key] = job
            self._queue.append(job)
            self._more.notify_all()

    def _take(self, key, wait: float):
        """What came of a job. Somebody is waiting for it now, so it goes to the front, but nobody waits longer than this."""
        with self._more:
            job = self._jobs.get(key)
            if job is None:
                return None
            if wait:                                        # also when it is being asked for right now: it may have to be asked for twice
                job.rank = -1
                self._more.notify_all()
        if wait and self._ready():
            job.done.wait(wait)
        if not job.done.is_set():
            with self._more:                                # too late: the written line is said, and this one isn't wanted any more
                if self._jobs.get(key) is job:
                    del self._jobs[key]
                if job in self._queue:
                    self._queue.remove(job)
        return job.result

    def _ready(self) -> bool:
        return bool(self._prefs.get("model")) and self._status == "ready" and bool(self._model)

    def _work(self):
        while True:
            with self._more:
                while not self._closed and not (self._queue and self._ready()):
                    if self._status == "unreachable" and self._prefs.get("model") and self._queue and self._clock() - self._failed_at >= RETRY_SECONDS:
                        self._wake()
                    self._more.wait(1.0)
                if self._closed:
                    return
                job = min(self._queue, key=lambda j: (j.rank, j.order))
                self._queue.remove(job)
                model = self._model
            try:
                text = self._ollama.chat(model, [(who, what() if callable(what) else what) for who, what in job.messages], job.tokens, temperature=job.temperature)
            except Exception as e:
                logger.warning(f"The model did not answer: {e}")
                self._failed_at = self._clock()
                self._set_status("unreachable", _friendly(e))
                job.done.set()
                continue
            try:
                job.result = job.use(read_json(text))
            except Exception as e:
                logger.error(f"A reply could not be used: {e}", exc_info=True)
            job.tries -= 1
            with self._more:
                wanted = any(j is job for j in self._jobs.values())
                if job.result is None and job.tries > 0 and wanted:
                    self._queue.append(job)
                    continue
            job.done.set()

    def quiet(self) -> bool:
        """Whether there is nothing left to ask for. For the tests."""
        with self._more:
            return not self._queue and all(j.done.is_set() for j in self._jobs.values())

    # ------------------------------------------------------------------ the model

    def _wake(self):
        with self._more:
            if self._waking:
                self._once_more = True                      # another model was picked while this one was still loading
                return
            self._waking = True
        threading.Thread(target=self._wake_now, daemon=True).start()

    def _wake_now(self):
        try:
            self._set_status("starting")
            try:
                self._models = self._ollama.models()
            except Exception as e:
                self._models, self._model, self._failed_at = [], "", self._clock()
                self._set_status("unreachable", _friendly(e))
                return
            self._model = pick_model(self._models, self._prefs.get("model_name"))
            if not self._model:
                self._set_status("none", "Ollama has no chat model yet. Get one, for example with: ollama pull qwen3:8b")
                return
            try:                    # a local model takes seconds to load the first time. Load it now and not when the first question is asked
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
            with self._more:
                self._waking, again, self._once_more = False, self._once_more, False
                self._more.notify_all()
            if again and self._prefs.get("model") and not self._closed:
                self._wake()

    def _set_status(self, status: str, detail: str = ""):
        changed = (status, detail) != (self._status, self._detail)
        self._status, self._detail = status, detail
        if changed:
            self._send("keeper", self.public())


def _friendly(error) -> str:
    text = " ".join(str(error).split())
    if "11434" in text or "timed out" in text.lower() or ("refused" in text.lower() and "ollama refused" not in text.lower()):
        return "Ollama isn't answering."
    if "not found" in text.lower():
        return "Ollama doesn't have that model any more. Pick another one."
    return text[:200]
