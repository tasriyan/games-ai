"""
The Moon's voice.

The page names a moment; this decides whether she speaks, and who writes the line. An AI model writes
it when one is set up and answers in time. Otherwise a built-in line for tonight's moon is said, so she
never keeps the player waiting. The model never chooses her moves: those are plain code in the page.

The model is the one already set up for AI Minesweeper (OpenAI, Anthropic or Ollama). Its settings
file is read, never written.
"""
import json
import logging
import re
import threading
import time

from nine_moons.moon.lines import (
    BEATS, BUILT_IN_ONLY, FINAL, SMALL, TIERS, built_in_line, clean_facts, describe_moment, example_lines, fair, game_so_far)
from nine_moons.moon.sky import describe_night

logger = logging.getLogger(__name__)

MIN_GAP_SECONDS = 4.0         # small remarks keep at least this far apart
DEADLINE_SECONDS = 2.5        # how long to wait for the model before a built-in line steps in
FINAL_DEADLINE_SECONDS = 4.0  # a little longer for the line that ends a game
RETRY_SECONDS = 30.0          # after a failed call, how long before the model is tried again
MAX_CHARS = 135               # what fits on her scroll
MAX_WORDS = 30
HISTORY_TURNS = 4             # how much of a conversation she is reminded of

REMARK_RULES = (
    "You will be told one thing that just happened in the game. Reply with ONE short remark about exactly "
    "that, in character, spoken to the player.\n"
    "Rules:\n"
    "- At most 14 words. One or two short sentences.\n"
    "- Say \"you\" to the player and \"I\" for yourself.\n"
    "- Only the words you speak: no quotation marks, no emojis, no actions, no name label.\n"
    "- Say nothing you were not told. Do not invent moves, positions or scores.\n"
    "- Do not explain the rules and do not give advice.\n")

CHAT_RULES = (
    "The player may speak to you while you play. Answer what they said, in character.\n"
    "Rules:\n"
    "- At most 20 words. One or two short sentences.\n"
    "- Say \"you\" to the player and \"I\" for yourself.\n"
    "- Plain text only: no quotation marks, no emojis, no stage directions, no name label.\n"
    "- If they ask about the game, use only what you were told about it. Never tell them which move to play.\n")


def persona(about: dict) -> str:
    """Who she is tonight, for the model."""
    return (
        f"You are the Moon, a character in a board game. Tonight you are the {about['name']} Moon. {about['voice']}\n"
        "You are playing against a human, who plays the Sun. The player's pieces are gold suns and yours are "
        "moons. Three pieces of one side in a row along a line is an alignment, and it eclipses one of the other "
        "side's pieces, which leaves the board. A side left with two pieces, or with no move, loses the night.\n"
        f"Tonight you are {about['lit']} percent lit: {about['wits']}.\n\n")


# ---------------------------------------------------------------- tidying what a model sends back

_THINKING = re.compile(r"<think>.*?</think>|<think>.*", re.DOTALL | re.IGNORECASE)
_ASIDE = re.compile(r"\*[^*\n]{1,80}\*")
_LABEL = re.compile(r"^\s*(?:the\s+)?(?:[\w']+\s+)?(?:moon|assistant|ai)\s*:\s*", re.IGNORECASE)
_PICTURES = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
_QUOTES = "\"'“”‘’"


def tidy(text: str, max_chars: int = MAX_CHARS) -> str:
    """The words to show: no reasoning, no stage directions, no name label, no wrapping quotes, one line."""
    text = _THINKING.sub(" ", str(text or ""))
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = lines[0] if lines else ""
    text = _PICTURES.sub("", _ASIDE.sub(" ", text))
    text = re.sub(r"\s+", " ", text).strip()
    text = _LABEL.sub("", text)
    while len(text) >= 2 and text[0] in _QUOTES and text[-1] in _QUOTES:
        text = text[1:-1].strip()
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    if len(text) > max_chars:
        cut = text[:max_chars]
        stop = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        text = cut[:stop + 1] if stop > max_chars // 3 else cut.rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return text


def sayable(text: str) -> bool:
    return bool(re.search(r"[A-Za-z]", text)) and len(text.split()) <= MAX_WORDS


# ---------------------------------------------------------------- the model

def read_ai_settings(settings_file: str) -> dict:
    """The provider, model and key chosen in AI Minesweeper's settings. Read only."""
    try:
        with open(settings_file, "r", encoding="utf-8") as f:
            ai = (json.load(f) or {}).get("ai") or {}
    except FileNotFoundError:
        return {}
    except Exception as e:
        logger.error(f"Could not read the AI settings: {e}")
        return {}
    key = str(ai.get("api_key") or "")
    return {
        "provider": str(ai.get("provider") or ""),
        "model": str(ai.get("model") or ""),
        "api_key": key if key.strip("-") else "",
    }


def connect_model(settings: dict):
    """Build the model from Minesweeper's providers. Returns invoke(messages, max_tokens) -> text,
    where messages is a list of (role, content). The imports are slow, so this runs off the main thread."""
    from minesweeper.ai.llm.base_provider import LLMMessage
    from minesweeper.ai.llm.provider_factory import create_llm_provider

    provider = create_llm_provider(provider=settings["provider"], api_key=settings["api_key"], model=settings["model"])

    def invoke(messages, max_tokens):
        reply = provider.invoke([LLMMessage(role=role, content=content) for role, content in messages],
                                temperature=0.8, max_tokens=max_tokens)
        content = getattr(reply, "content", "")
        if isinstance(content, list):   # some providers answer in parts
            content = " ".join(part.get("text", "") if isinstance(part, dict) else str(part) for part in content)
        return str(content or "")

    return invoke


class _Pending:
    """One remark the model has been asked for."""

    def __init__(self, beat, facts, about, game):
        self.beat = beat
        self.facts = facts
        self.about = about
        self.game = game
        self.final = TIERS[beat] == FINAL
        self.fallback_sent = False
        self.timer = None


class MoonVoice:
    def __init__(self, settings_file: str, almanac, prefs, send, connect=connect_model, clock=time.monotonic):
        """send(event_name, data) delivers something to every open page."""
        self._settings_file = settings_file
        self._almanac = almanac
        self._prefs = prefs
        self._send = send
        self._connect = connect
        self._clock = clock

        self._lock = threading.Lock()
        self._settings = {}
        self._invoke = None
        self._status = "starting"   # the model's own state: none | starting | ready | unreachable | error
        self._detail = ""
        self._waking = False
        self._failed_at = -1e9

        self._pending = None
        self._last_at = -1e9
        self._last_line = ""
        self._last_say = None
        self._game = ""
        self._history = []
        self._chatting = False

    # ------------------------------------------------------------------ what the page can ask for

    def public(self) -> dict:
        """What the page shows about her voice. The key never leaves Python."""
        wanted = bool(self._prefs.get("model"))
        return {
            "wanted": wanted,
            "status": self._status if wanted else "builtin",   # builtin | none | starting | ready | unreachable | error
            "detail": self._detail,
            "provider": self._settings.get("provider", ""),
            "model": self._settings.get("model", ""),
            "last_say": self._last_say,
        }

    def start(self):
        """Wake the model in the background so the window opens straight away."""
        if self._prefs.get("model"):
            self._wake()

    def set_wanted(self, wanted: bool) -> dict:
        """The player chose who writes her words: the model, or the built-in lines."""
        self._prefs.update({"model": bool(wanted)})
        if wanted:
            self._wake()
        else:
            with self._lock:
                self._drop_pending()
            self._send("voice", self.public())
        return self.public()

    def moment(self, beat: str, facts, night: str, game) -> dict:
        """Something worth a remark happened. Decide whether she speaks, and who writes the line."""
        about = describe_night(night)
        if beat not in BEATS or about is None:
            return {"ok": False, "error": "Unknown moment."}
        facts = clean_facts(facts)
        game = str(game or "")[:64]
        now = self._clock()
        pending = None
        with self._lock:
            waiting = self._pending is not None and not self._pending.fallback_sent
            if TIERS[beat] == SMALL and (waiting or now - self._last_at < MIN_GAP_SECONDS):
                return {"ok": True, "spoke": False}
            self._last_at = now
            self._game = game
            if beat == "hello":
                self._history = []
            self._drop_pending()
            if beat not in BUILT_IN_ONLY and self._usable(now):
                pending = _Pending(beat, facts, about, game)
                self._pending = pending

        if pending is None:
            self._say_built_in(beat, facts, about, game)
            return {"ok": True, "spoke": True, "waiting": False}

        pending.timer = threading.Timer(FINAL_DEADLINE_SECONDS if pending.final else DEADLINE_SECONDS,
                                        self._on_deadline, [pending])
        pending.timer.daemon = True
        pending.timer.start()
        threading.Thread(target=self._ask, args=(pending,), daemon=True).start()
        return {"ok": True, "spoke": True, "waiting": True}

    def chat(self, message, night: str, facts) -> dict:
        """The player said something to her. Only a model can answer."""
        message = " ".join(str(message or "").split())[:300]
        about = describe_night(night)
        if not message or about is None:
            return {"ok": False, "error": "Nothing to say."}
        if not self._prefs.get("model"):
            return {"ok": False, "error": "She can only answer you when a model writes her words. Switch her words to the model first."}
        with self._lock:
            if not self._usable(self._clock()):
                return {"ok": False, "error": self._why_silent()}
            if self._chatting:
                return {"ok": False, "error": "She is still answering."}
            self._chatting = True
        threading.Thread(target=self._answer, args=(message, about, clean_facts(facts)), daemon=True).start()
        return {"ok": True}

    # ------------------------------------------------------------------ the model

    def _wake(self):
        with self._lock:
            if self._waking:
                return
            self._waking = True
        threading.Thread(target=self._wake_now, daemon=True).start()

    def _wake_now(self):
        try:
            self._set_status("starting")
            settings = read_ai_settings(self._settings_file)
            self._settings = {k: settings.get(k, "") for k in ("provider", "model")}
            if not settings.get("provider") or not settings.get("model"):
                self._invoke = None
                self._set_status("none", "No AI model is set up yet. Choose one in AI Minesweeper's settings.")
                return
            if settings["provider"].lower() != "ollama" and not settings["api_key"]:
                self._invoke = None
                self._set_status("error", f"{settings['provider']} needs an API key. Add it in AI Minesweeper's settings.")
                return
            invoke = self._connect(settings)
            # A local model takes seconds to load the first time. Load it now, not on her first remark.
            if settings["provider"].lower() == "ollama":
                try:
                    invoke([("user", "Hi")], 1)
                except Exception as e:
                    self._invoke = invoke
                    self._failed_at = self._clock()
                    self._set_status("unreachable", _friendly(e))
                    return
            self._invoke = invoke
            self._set_status("ready")
        except Exception as e:
            logger.error(f"The model could not be set up: {e}", exc_info=True)
            self._invoke = None
            self._set_status("error", _friendly(e))
        finally:
            with self._lock:
                self._waking = False

    def _usable(self, now: float) -> bool:
        if self._invoke is None or not self._prefs.get("model"):
            return False
        return self._status == "ready" or (self._status == "unreachable" and now - self._failed_at >= RETRY_SECONDS)

    def _messages(self, pending: _Pending) -> list:
        """What the model is sent for one remark: who she is, what happened, and lines in the right spirit."""
        parts = [describe_moment(pending.beat, pending.facts)]
        if pending.final or pending.beat == "hello":
            parts.append("Your history with this player: " + self._almanac.record_sentence(counting_tonight=pending.final))
        examples = example_lines(pending.about["month"], pending.beat, pending.facts)
        if examples:
            parts.append("Remarks in the right spirit: " + " / ".join(f'"{line}"' for line in examples))
        parts.append("Your remark, in new words and the same spirit:")
        return [("system", persona(pending.about) + REMARK_RULES), ("user", "\n".join(parts))]

    def _ask(self, pending: _Pending):
        text, error = "", ""
        try:
            text = self._invoke(self._messages(pending), 70)
        except Exception as e:
            logger.warning(f"The model did not answer for {pending.beat}: {e}")
            error = str(e) or "No answer."
        self._answered(pending, text, error)

    def _on_deadline(self, pending: _Pending):
        """The model has not answered in time: say a built-in line now."""
        with self._lock:
            if self._pending is not pending or pending.fallback_sent:
                return
            pending.fallback_sent = True
            if not pending.final:
                self._pending = None   # only the line that ends a game may still be replaced by a late answer
        self._say_built_in(pending.beat, pending.facts, pending.about, pending.game)

    def _answered(self, pending: _Pending, text: str, error: str):
        with self._lock:
            current = self._pending is pending
            if current:
                self._pending = None
                if pending.timer:
                    pending.timer.cancel()
            late = pending.fallback_sent
            same_game = pending.game == self._game

        text = "" if error else tidy(text)
        if error or not text.strip():
            self._model_failed(error or "The model sent nothing back.")
        else:
            self._model_answered()
        if not text or not sayable(text) or not fair(pending.beat, text, pending.facts):
            if text:
                logger.info(f"The model's remark for {pending.beat} was not used: {text!r}")
            if current and not late:
                self._say_built_in(pending.beat, pending.facts, pending.about, pending.game)
            return
        if not current or (late and not (pending.final and same_game)):
            return   # overtaken by a newer moment, or too late to matter
        self._say(text, "remark", "model", pending.beat, pending.game, pending.about)

    def _answer(self, message: str, about: dict, facts: dict):
        try:
            said = [("system", persona(about) + CHAT_RULES)]
            for theirs, hers in self._history[-HISTORY_TURNS:]:
                said += [("user", theirs), ("assistant", hers)]
            so_far = game_so_far(facts)
            said.append(("user", (f"The state of the game: {so_far}\n" if so_far else "") +
                         f"The player says: {message}\nYour answer, as the Moon:"))
            reply = tidy(self._invoke(said, 90))
            if not reply or not sayable(reply):
                raise ValueError("The model sent nothing she could say.")
            self._model_answered()
            self._history = (self._history + [(f"The player says: {message}", reply)])[-HISTORY_TURNS:]
            self._say(reply, "chat", "model", "", self._game, about)
        except Exception as e:
            logger.warning(f"The model did not answer the player: {e}")
            self._model_failed(str(e))
            self._send("notice", {"text": "She did not answer. " + self._why_silent()})
        finally:
            with self._lock:
                self._chatting = False

    # ------------------------------------------------------------------ saying things

    def _say_built_in(self, beat: str, facts: dict, about: dict, game: str):
        line = built_in_line(about["month"], beat, facts, avoid=self._last_line)
        if line:
            self._last_line = line
            self._say(line, "remark", "builtin", beat, game, about)

    def _say(self, text: str, kind: str, source: str, beat: str, game: str, about: dict):
        self._last_say = {"text": text, "kind": kind, "source": source, "beat": beat, "game": game, "night": about["night"]}
        self._send("say", self._last_say)

    def _drop_pending(self):
        """Call with the lock held."""
        if self._pending is not None:
            if self._pending.timer:
                self._pending.timer.cancel()
            self._pending = None

    def _model_answered(self):
        if self._status == "unreachable":
            self._set_status("ready")

    def _model_failed(self, error: str):
        self._failed_at = self._clock()
        if self._status in ("ready", "unreachable"):
            self._set_status("unreachable", _friendly(error))

    def _set_status(self, status: str, detail: str = ""):
        self._status = status
        self._detail = detail
        self._send("voice", self.public())

    def _why_silent(self) -> str:
        if self._status == "starting":
            return "The model is still waking up. Try again in a moment."
        return self._detail or "The model cannot be reached right now."


def _friendly(error) -> str:
    text = " ".join(str(error).split())
    if "11434" in text or ("llama" in text.lower() and "onnect" in text):
        return "Ollama is not answering. Start Ollama, then switch her words to the model again."
    if "No module named" in text:
        return "The AI packages are not installed. Run: pip install -r minesweeper/requirements.txt"
    return text[:200]
