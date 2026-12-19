"""Tidy up what a model sends back before it is shown to the player."""
import re

from minesweeper.ai.companion.theme_change_response import remove_theme_change_pattern

MOODS = ("happy", "peaceful", "sad", "stressed", "bored", "angry", "neutral")

_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_THINK_OPEN = re.compile(r"<think>.*", re.DOTALL | re.IGNORECASE)
_MOOD_TAG = re.compile(r"\**\bMOOD\b\**\s*[:=]\s*\**\s*([A-Za-z]+)[\s.*]*")  # capitals only, so prose about a mood is left alone
_MOOD_IN_JSON = re.compile(r'"mood"\s*:\s*"([A-Za-z]+)"', re.IGNORECASE)
_SPEAKER = re.compile(r"^\s*(assistant|ai|companion)\s*:\s*", re.IGNORECASE)
_QUOTES = "\"'“”‘’"
_ASIDE = re.compile(r"\*([^*\n]{1,80})\*")


def _drop_stage_directions(text: str) -> str:
    """Small models love *grins* and *lets out a howl*. Drop those; keep a word that was only *stressed*."""
    def fix(match):
        inner = match.group(1).strip()
        before = text[:match.start()].rstrip()
        standalone = not before or before[-1] in ".!?,;:…"
        return " " if " " in inner or standalone else inner
    return _ASIDE.sub(fix, text)


def strip_thinking(text: str) -> str:
    """Drop the reasoning some models (qwen3 and friends) print before their answer."""
    text = _THINK_BLOCK.sub(" ", text or "")
    return _THINK_OPEN.sub(" ", text)


def extract_mood(text: str):
    """Find the mood the model named: a 'MOOD: word' tag, or the mood inside a THEME_CHANGE block
    even when the rest of that block is broken. Returns one of MOODS or None."""
    text = strip_thinking(text)
    for pattern in (_MOOD_TAG, _MOOD_IN_JSON):
        found = pattern.findall(text)
        if found:
            mood = found[-1].lower()
            if mood in MOODS:
                return mood
    return None


def clean_reply(text: str, speaker: str = "", max_chars: int = 0) -> str:
    """The words to show: no reasoning, no theme block, no mood tag, no speaker label, no wrapping quotes."""
    text = strip_thinking(text)
    text = remove_theme_change_pattern(text)
    text = re.sub(r"THEME_?CHANGE\s*:.*", " ", text, flags=re.DOTALL)  # a theme block cut off mid-way
    text = _MOOD_TAG.sub(" ", text)
    text = re.sub(r"\**\bMOOD\b\**\s*[:=]?\s*$", " ", text)  # a tag left hanging with no word after it
    text = _drop_stage_directions(text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    text = _SPEAKER.sub("", text)
    if speaker and text.lower().startswith(speaker.lower() + ":"):
        text = text[len(speaker) + 1:].strip()
    if len(text) >= 2 and text[0] in _QUOTES and text[-1] in _QUOTES:
        text = text[1:-1].strip()
    if max_chars and len(text) > max_chars:
        cut = text[:max_chars]
        stop = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        text = cut[:stop + 1] if stop > max_chars // 3 else cut.rsplit(" ", 1)[0] + "…"
    return text
