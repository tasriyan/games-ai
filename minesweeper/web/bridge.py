"""
The hotel screen's place on the event bus.

It stands where the Tk board, chat panel, progress panel, AI switch and settings dialog stood:
it publishes what the player does and forwards what the companion says to the web page.
It also decides when the companion remarks on the game, and records best times itself.
"""
import logging
import re
import threading
import time
import uuid

from minesweeper.ai.companion.house_lines import (
    BEATS, FINAL_BEATS, FORCED_BEATS, HOUSE_ONLY_BEATS, house_line)
from minesweeper.game.event_dispatcher import Component, EventDispatcher, Events
from minesweeper.game.game_config_manager import GameConfigManager
from minesweeper.game.game_scores_manager import GameScoresManager
from minesweeper.game.llm_config_manager import LLMConfigManager
from minesweeper.web.prefs import SIZES, HotelPrefs

logger = logging.getLogger(__name__)

PERSONAS = [
    "General friendly AI",
    "Oscar Wilde",
    "Sherlock Holmes",
    "Captain Jack Sparrow",
    "Einstein",
    "Shakespeare",
    "Robin Williams",
]
CUSTOM_PERSONA = "Custom..."

# The seven moods the companion can name, and the five skies the hotel has.
SKY_FOR_MOOD = {
    "happy": "golden",
    "peaceful": "snow",
    "stressed": "snow",
    "angry": "snow",
    "sad": "rain",
    "bored": "carnival",
    "neutral": "night",
}

MIN_GAP_SECONDS = 10.0       # at most one unprompted remark in this long
DEADLINE_SECONDS = 2.5       # how long to wait for the model before a built-in line steps in
FINAL_DEADLINE_SECONDS = 4.0  # a little longer for the line that ends a game
STALE_SECONDS = 30.0         # a model call older than this no longer blocks new remarks
FACT_KEYS = ("n", "t", "b", "v", "left", "secs")

# Wins that are not a new best time. A small model sometimes calls them a record anyway,
# and the player then waits for fireworks that will not come. Such a remark is not shown.
NOT_A_RECORD_BEATS = {"win", "win_close"}
_CLAIMS_A_RECORD = re.compile(
    r"\bnew (record|best)\b|\brecord[- ]?(break|sett)|\bpersonal best\b"
    r"|\b(set|sets|setting|broke|broken|beat|beaten|beating|smash\w*|shatter\w*|shav\w*|topp\w*)\b[^.!?]{0,40}\b(record|best)\b",
    re.IGNORECASE)


def claims_a_record(text: str) -> bool:
    return bool(_CLAIMS_A_RECORD.search(text or ""))


def difficulty_name(width: int, height: int, mines: int) -> str:
    """The key used in scores.json, the same one the Tk game writes."""
    return f"{width}x{height} ({mines} mines)"


class _Pending:
    """One remark the model has been asked for."""

    def __init__(self, beat, facts, game_id):
        self.rid = uuid.uuid4().hex
        self.beat = beat
        self.facts = facts
        self.game_id = game_id
        self.final = beat in FINAL_BEATS
        self.asked_at = time.monotonic()
        self.fallback_sent = False
        self.timer = None


class HotelBridge(Component):
    def __init__(self,
                 dispatcher: EventDispatcher,
                 llm_mgr: LLMConfigManager,
                 game_mgr: GameConfigManager,
                 scores_mgr: GameScoresManager,
                 prefs: HotelPrefs,
                 send):
        """send(event_name, data) delivers something to every open hotel page."""
        super().__init__(dispatcher)
        self._llm_mgr = llm_mgr
        self._game_mgr = game_mgr
        self._scores_mgr = scores_mgr
        self._prefs = prefs
        self._send = send

        self._lock = threading.Lock()
        self._coordinator = None
        self._provider = None
        self._ai_status = "off"      # off | starting | ready | unreachable | error
        self._ai_detail = ""
        self._starting = False

        self._game_id = 0
        self._pending = None
        self._last_remark_at = -1e9
        self._last_house_line = ""
        self._last_say = None
        self._greeted = False
        self._sky = prefs.get("sky")

        self.subscribe(Events.AI_WROTE_SOMETHING, self._on_ai_wrote)
        self.subscribe(Events.MOOD_CHANGED, self._on_mood_changed)

    # ------------------------------------------------------------------ what the page can ask for

    def state(self) -> dict:
        """Everything the page needs to draw itself. The stored API key never leaves Python."""
        name, description = self._game_mgr.get_player()
        persona = self._game_mgr.get_persona()
        custom = self._game_mgr.get_custom_persona()
        is_custom = persona not in PERSONAS
        return {
            "player": {"name": name, "description": description},
            "ai": {
                "enabled": self._game_mgr.is_ai_enabled(),
                "status": self._ai_status,
                "detail": self._ai_detail,
                "provider": self._game_mgr.get_llm_provider(),
                "model": self._game_mgr.get_model(),
                "persona": persona,
                "persona_choice": CUSTOM_PERSONA if is_custom and custom else (persona if not is_custom else PERSONAS[0]),
                "custom_persona": custom,
                "has_key": self._has_saved_key(),
            },
            "providers": [
                {"name": p, "models": self._llm_mgr.get_models_for_provider(p), "needs_key": p.lower() != "ollama"}
                for p in self._llm_mgr.get_provider_names()
            ],
            "personas": PERSONAS + [CUSTOM_PERSONA],
            "prefs": self._prefs.all(),
            "sky": self._sky,
            "bests": self._bests(),
            "last_say": self._last_say,
        }

    def start(self):
        """Wake the companion in the background so the window opens straight away."""
        if self._game_mgr.is_ai_enabled():
            self._start_ai()

    def new_game(self, size_key: str, game_id: int) -> dict:
        if size_key not in SIZES:
            return {"ok": False, "error": "Unknown board size."}
        width, height, mines = SIZES[size_key]
        self._game_id = int(game_id)
        if self._prefs.get("size") != size_key:
            self._prefs.update({"size": size_key})
            self.publish(Events.DIFFICULTY_CHANGED, {'width': width, 'height': height, 'mines': mines})
        self.publish(Events.NEW_GAME)
        self.moment("fresh" if self._greeted else "hello", {}, game_id)
        self._greeted = True
        return {"ok": True}

    def won(self, size_key: str, seconds, game_id: int) -> dict:
        """Check the time against the best for this size and record it. Plain Python, no model involved."""
        if size_key not in SIZES:
            return {"ok": False, "error": "Unknown board size."}
        seconds = max(0, int(seconds))
        difficulty = difficulty_name(*SIZES[size_key])
        player = self._game_mgr.get_player()[0] or "Player"

        is_record, previous = self._scores_mgr.check_and_record(seconds, difficulty, player)
        previous_seconds = previous.time_seconds if previous else None

        self.publish(Events.GAME_WON, {'time_seconds': seconds, 'difficulty': difficulty})
        if is_record:
            self.publish(Events.NEW_HIGH_SCORE, {
                'time_seconds': seconds, 'difficulty': difficulty, 'previous_seconds': previous_seconds})

        self.moment(self._win_beat(seconds, previous_seconds), {"t": seconds, "b": previous_seconds}, game_id)
        return {
            "ok": True,
            "record": is_record,
            "first": previous is None,
            "previous": previous_seconds,
            "best": seconds if is_record else previous_seconds,
            "bests": self._bests(),
        }

    def moment(self, beat: str, facts: dict, game_id, game_line: str = "") -> dict:
        """Something worth a remark happened. Decide whether the companion speaks, and who writes the line."""
        if beat not in BEATS:
            return {"ok": False, "error": "Unknown moment."}
        facts = {k: int(v) for k, v in (facts or {}).items()
                 if k in FACT_KEYS and isinstance(v, (int, float)) and not isinstance(v, bool)}
        self._game_id = int(game_id)
        if beat.startswith("boom"):
            self.publish(Events.GAME_LOST)

        if not self._game_mgr.is_ai_enabled():
            return {"ok": True, "spoke": False}

        forced = beat in FORCED_BEATS
        house_only = beat in HOUSE_ONLY_BEATS
        now = time.monotonic()
        pending = None
        with self._lock:
            in_flight = self._pending is not None and now - self._pending.asked_at < STALE_SECONDS
            if not forced and not house_only and (now - self._last_remark_at < MIN_GAP_SECONDS or in_flight):
                return {"ok": True, "spoke": False}
            if not house_only:
                self._last_remark_at = now
            if house_only or not self._model_usable():
                if self._pending is not None:
                    self._pending.timer and self._pending.timer.cancel()
                    self._pending = None
            else:
                if self._pending is not None and self._pending.timer:
                    self._pending.timer.cancel()
                pending = _Pending(beat, facts, self._game_id)
                self._pending = pending

        if pending is None:
            self._say_house_line(beat, facts)
            return {"ok": True, "spoke": True}

        deadline = FINAL_DEADLINE_SECONDS if pending.final else DEADLINE_SECONDS
        pending.timer = threading.Timer(deadline, self._on_deadline, [pending.rid])
        pending.timer.daemon = True
        pending.timer.start()
        self.publish(Events.GAME_MOMENT, {
            'beat': beat, 'facts': facts, 'game': str(game_line)[:200], 'request_id': pending.rid})
        return {"ok": True, "spoke": True}

    def chat(self, message: str, game_line: str = "") -> dict:
        message = str(message or "").strip()[:500]
        if not message:
            return {"ok": False, "error": "Nothing to send."}
        if not self._game_mgr.is_ai_enabled():
            return {"ok": False, "error": "The companion is switched off."}
        if not self._model_usable():
            self._send("notice", {"text": self._why_no_companion()})
            return {"ok": True}
        game_line = str(game_line or "").strip()[:200]
        context = "\n".join(part for part in (
            f"- The game being played right now: {game_line}." if game_line else "",
            f"- {self._bests_sentence()}") if part)
        self.publish(Events.USER_WROTE_SOMETHING, {'message': message, 'context': context})
        return {"ok": True}

    def set_ai(self, enabled: bool) -> dict:
        enabled = bool(enabled)
        self._game_mgr.set_ai_enabled(enabled)
        if enabled:
            self.publish(Events.AI_ENABLED)
            self._start_ai()
        else:
            self.publish(Events.AI_DISABLED)
            with self._lock:
                if self._pending and self._pending.timer:
                    self._pending.timer.cancel()
                self._pending = None
            self._set_status("off")
        return {"ok": True, "ai": self.state()["ai"]}

    def set_sky(self, sky: str) -> dict:
        """The player picked a sky by hand."""
        self._prefs.update({"sky": sky})
        self._sky = self._prefs.get("sky")
        return {"ok": True, "sky": self._sky}

    def set_prefs(self, changes: dict) -> dict:
        return {"ok": True, "prefs": self._prefs.update(changes)}

    def save_settings(self, data: dict) -> dict:
        """Player and companion settings, saved to game.json in the format the Tk dialog used."""
        try:
            player_name = str(data.get("player_name", "")).strip()[:60]
            player_description = str(data.get("player_description", "")).strip()[:600]
            provider = str(data.get("provider", "")).strip()
            model = str(data.get("model", "")).strip()
            persona = str(data.get("persona", "")).strip()
            custom = str(data.get("custom_persona", "")).strip()[:2000]
            new_key = str(data.get("api_key", "")).strip()
            enabled = bool(data.get("ai_enabled", self._game_mgr.is_ai_enabled()))

            if provider not in self._llm_mgr.get_provider_names():
                return {"ok": False, "error": "Please choose a provider."}
            if model not in self._llm_mgr.get_models_for_provider(provider):
                return {"ok": False, "error": "Please choose a model."}
            if persona == CUSTOM_PERSONA:
                if not custom:
                    return {"ok": False, "error": "Please describe your custom companion. The first line is their name."}
                persona = custom.splitlines()[0].strip()[:60]
            elif persona in PERSONAS:
                custom = ""
            else:
                return {"ok": False, "error": "Please choose a persona."}

            same_provider = provider == self._game_mgr.get_llm_provider()
            api_key = new_key or (self._game_mgr.get_api_key() if same_provider else "")
            needs_key = provider.lower() != "ollama"
            if enabled and needs_key and not self._is_real_key(api_key):
                return {"ok": False, "error": f"{provider} needs an API key."}

            # Building the provider checks the choice before anything is written.
            if enabled:
                from minesweeper.ai.llm.provider_factory import create_llm_provider
                create_llm_provider(provider=provider, api_key=api_key, model=model)

            saved = self._game_mgr.save(
                player_name=player_name,
                player_description=player_description,
                ai_enabled=enabled,
                llm_provider=provider,
                api_key=api_key,
                model=model,
                persona_data={
                    "player_name": player_name,
                    "player_description": player_description,
                    "persona_description": custom,
                    "persona": persona,
                })
            if not saved:
                return {"ok": False, "error": "The settings file could not be written."}
        except Exception as e:
            logger.error(f"Error saving settings: {e}")
            return {"ok": False, "error": self._friendly(e)}

        if self._coordinator is not None:
            self.publish(Events.NEW_AI_CONFIG, {
                "api_key": api_key, "provider_name": provider, "model": model, "persona": persona})
        if enabled:
            self.publish(Events.AI_ENABLED)
            self._start_ai()
        else:
            self.publish(Events.AI_DISABLED)
            self._set_status("off")
        return {"ok": True, "state": self.state()}

    def test_connection(self, data: dict) -> dict:
        provider = str(data.get("provider", "")).strip()
        model = str(data.get("model", "")).strip()
        api_key = str(data.get("api_key", "")).strip()
        if provider not in self._llm_mgr.get_provider_names() or not model:
            return {"ok": False, "error": "Choose a provider and a model first."}
        if not api_key and provider == self._game_mgr.get_llm_provider():
            api_key = self._game_mgr.get_api_key()
        if provider.lower() != "ollama" and not self._is_real_key(api_key):
            return {"ok": False, "error": f"{provider} needs an API key."}
        try:
            from minesweeper.ai.llm.connection_tests import test_api_connection_with_provider
            ok = test_api_connection_with_provider(provider=provider, model=model, api_key=api_key)
        except Exception as e:
            return {"ok": False, "error": self._friendly(e)}
        return {"ok": bool(ok), "error": "" if ok else "No answer. Check the provider, the model and the key."}

    # ------------------------------------------------------------------ the companion

    def _start_ai(self):
        with self._lock:
            if self._starting:
                return
            self._starting = True
        threading.Thread(target=self._init_ai, daemon=True).start()

    def _init_ai(self):
        """Build the provider and the LangGraph coordinator (slow imports), then wake the model."""
        try:
            self._set_status("starting")
            provider_name = self._game_mgr.get_llm_provider()
            model = self._game_mgr.get_model()
            if not provider_name or not model:
                raise ValueError("Choose a provider and a model in Settings to wake the companion.")

            if self._coordinator is None:
                from minesweeper.ai.llm.provider_factory import create_llm_provider
                from minesweeper.ai.multi_agents_coordinator import MultiAgentCoordinator
                self._provider = create_llm_provider(
                    provider=provider_name, api_key=self._game_mgr.get_api_key(), model=model)
                self._coordinator = MultiAgentCoordinator(
                    self.dispatcher, self._provider, self._game_mgr, self._scores_mgr, style="hotel")
            if self._game_mgr.is_ai_enabled():
                self._coordinator.set_as_active()
            self._warm_up(provider_name)
        except Exception as e:
            logger.error(f"The companion could not start: {e}", exc_info=True)
            self._set_status("error", self._friendly(e))
        finally:
            with self._lock:
                self._starting = False

    def _warm_up(self, provider_name: str):
        """A local model takes seconds to load the first time. Load it now, not on the first remark."""
        if provider_name.lower() != "ollama":
            self._set_status("ready" if self._game_mgr.is_ai_enabled() else "off")
            return
        try:
            from minesweeper.ai.llm.base_provider import LLMMessage
            from minesweeper.ai.llm.provider_factory import create_llm_provider
            provider = create_llm_provider(
                provider=provider_name, api_key=self._game_mgr.get_api_key(), model=self._game_mgr.get_model())
            provider.invoke([LLMMessage(role="user", content="Hi")], temperature=0.1, max_tokens=1)
            self._set_status("ready" if self._game_mgr.is_ai_enabled() else "off")
        except Exception as e:
            logger.warning(f"Warm-up failed: {e}")
            if self._game_mgr.is_ai_enabled():
                self._set_status("unreachable", self._friendly(e))

    def _model_usable(self) -> bool:
        coordinator = self._coordinator
        return (coordinator is not None and hasattr(coordinator, "app")
                and self._ai_status in ("ready", "unreachable"))

    def _on_deadline(self, rid: str):
        """The model has not answered in time: say a built-in line now."""
        with self._lock:
            pending = self._pending
            if pending is None or pending.rid != rid or pending.fallback_sent:
                return
            pending.fallback_sent = True
        self._say_house_line(pending.beat, pending.facts)

    def _on_ai_wrote(self, event):
        data = event.data or {}
        message = data.get("message", "")
        if data.get("kind") != "remark":
            if message:
                self._model_answered()
                self._say(message, "chat", "model")
            else:
                self._model_failed(data.get("error", ""))
                self._send("notice", {"text": self._why_no_companion()})
            return

        with self._lock:
            pending = self._pending
            if pending is None or pending.rid != data.get("request_id"):
                return  # an answer to a moment that has been overtaken
            self._pending = None
            if pending.timer:
                pending.timer.cancel()
            late = pending.fallback_sent
            current_game = pending.game_id == self._game_id

        if not message:
            self._model_failed(data.get("error", ""))
            if not late:
                self._say_house_line(pending.beat, pending.facts)
            return
        self._model_answered()
        if pending.beat in NOT_A_RECORD_BEATS and claims_a_record(message):
            logger.info(f"The model called a plain win a record ({message!r}); saying a built-in line instead")
            if not late:
                self._say_house_line(pending.beat, pending.facts)
            return
        # A late answer may still replace the built-in line, but only for the line that ended this very game.
        if late and not (pending.final and current_game):
            return
        self._say(message, "remark", "model", pending.beat)

    def _on_mood_changed(self, event):
        mood = (event.data or {}).get("mood", "")
        sky = SKY_FOR_MOOD.get(mood)
        if sky:
            self._sky = sky
            self._prefs.update({"sky": sky})
            self._send("sky", {"sky": sky, "mood": mood})

    def _say_house_line(self, beat: str, facts: dict):
        line = house_line(self._game_mgr.get_persona(), beat, facts, avoid=self._last_house_line)
        if line:
            self._last_house_line = line
            self._say(line, "remark", "house", beat)

    def _say(self, text: str, kind: str, source: str, beat: str = ""):
        self._last_say = {"who": self._game_mgr.get_persona(), "text": text, "kind": kind,
                          "source": source, "beat": beat}
        self._send("say", self._last_say)

    def _model_answered(self):
        if self._ai_status == "unreachable":
            self._set_status("ready")

    def _model_failed(self, error: str):
        if self._ai_status == "ready":
            self._set_status("unreachable", self._friendly(error))

    def _set_status(self, status: str, detail: str = ""):
        self._ai_status = status
        self._ai_detail = detail
        self._send("ai", {"enabled": self._game_mgr.is_ai_enabled(), "status": status, "detail": detail,
                          "persona": self._game_mgr.get_persona()})

    def _why_no_companion(self) -> str:
        if self._ai_status == "starting":
            return "The companion is still waking up. Try again in a moment."
        return self._ai_detail or "The companion cannot be reached right now. Check Settings."

    # ------------------------------------------------------------------ small helpers

    @staticmethod
    def _win_beat(seconds: int, previous_seconds) -> str:
        if previous_seconds is None:
            return "win_first"
        if seconds < previous_seconds:
            return "win_best"
        return "win_close" if seconds - previous_seconds <= 5 else "win"

    def _bests(self) -> dict:
        bests = {}
        for key, size in SIZES.items():
            record = self._scores_mgr.get_best_time(difficulty_name(*size))
            bests[key] = record.time_seconds if record else None
        return bests

    def _bests_sentence(self) -> str:
        parts = [f"{seconds} seconds on the {SIZES[key][0]} by {SIZES[key][1]} hotel"
                 for key, seconds in self._bests().items() if seconds is not None]
        player = self._game_mgr.get_player()[0] or "The player"
        if not parts:
            return f"{player} has no best time yet: no game has been won."
        return f"{player}'s best times: " + "; ".join(parts) + ". No best time yet on the other sizes."

    @staticmethod
    def _is_real_key(api_key: str) -> bool:
        return bool(api_key) and api_key.strip("-") != ""

    def _has_saved_key(self) -> bool:
        return self._is_real_key(self._game_mgr.get_api_key())

    @staticmethod
    def _friendly(error) -> str:
        text = " ".join(str(error).split())
        if "11434" in text or "Ollama" in text and "onnect" in text:
            return "Ollama is not answering. Start Ollama, then switch the companion off and on again."
        return text[:200]
