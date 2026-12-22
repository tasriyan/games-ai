"""
The sky: how full the Moon is on a night, and which of the twelve moons she is that month.

The same sums are in nine_moons/web/static/js/sky.js, where the page uses them to set her skill.
Here they decide whether a win counts as a total eclipse, and tell the model who she is tonight.
"""
import math
import re
from datetime import datetime, timezone

SYNODIC = 29.530588853                                         # days from one new moon to the next
A_NEW_MOON = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)  # one that astronomers timed, to count from
FULL = 0.94                                                    # lit this much or more, she counts as full

# The moons of the almanac year, January first: name, temper (shown on the page), and how she talks.
MOONS = [
    ("Wolf", "hungry; goes straight for your pieces",
     "You talk like a hunter: hungry, direct and fond of the chase. Short sentences."),
    ("Snow", "quiet; smothers the board",
     "You speak softly and seldom, about silence, drifts and things being covered over."),
    ("Worm", "patient; undermines from below",
     "You are patient and earthy. You speak of digging, roots and slow work underneath."),
    ("Pink", "sweet-spoken; sets pretty traps",
     "You are sugary and polite, calling the player 'dear', with compliments that carry a sting."),
    ("Flower", "generous; lets you build, then prunes",
     "You are a fond gardener: warm and generous, and always holding the shears."),
    ("Strawberry", "playful; gambles on long shots",
     "You are playful and a gambler. You make bets, dares and jokes."),
    ("Buck", "proud; charges the centre",
     "You are proud and headstrong. You speak of charging, antlers and never giving way."),
    ("Sturgeon", "old and slow; forgets nothing",
     "You are ancient and unhurried. You have seen every game before and you forget none of them."),
    ("Harvest", "gathers whatever you leave lying about",
     "You are a thrifty reaper: brisk and practical, always counting what you have gathered."),
    ("Hunter's", "stalks one piece all game",
     "You are a stalker: watchful and sparing with words, always tracking something."),
    ("Beaver", "builds walls; hard to break",
     "You are a builder: stubborn and practical. You speak of walls, dams and timber."),
    ("Cold", "curt and exact; wastes nothing",
     "You are curt, dry and exact. You waste no words and show little feeling."),
]

_NIGHT = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def moon_at(when: datetime) -> dict:
    """Her phase at a moment in time. f is the fraction lit, 0 to 1."""
    if when.tzinfo is None:
        when = when.astimezone()   # a time with no zone is taken as local time
    days = (when - A_NEW_MOON).total_seconds() / 86400
    age = days % SYNODIC
    return {"age": age, "f": (1 - math.cos(2 * math.pi * age / SYNODIC)) / 2, "waxing": age < SYNODIC / 2}


def night_time(night: str):
    """A night is named by its date, "2026-12-20". Her phase is read at nine that evening, local time.
    Returns None when the name is not a real date."""
    found = _NIGHT.match(night or "")
    if not found:
        return None
    try:
        return datetime(int(found[1]), int(found[2]), int(found[3]), 21, 0).astimezone()
    except (ValueError, OverflowError, OSError):
        return None


def wits_for(f: float) -> str:
    if f < 0.06:
        return "new, and playing almost blind"
    if f < 0.35:
        return "a crescent, and overlooking a good deal"
    if f < 0.65:
        return "half lit, an even match"
    if f < FULL:
        return "gibbous: sharp, with the odd lapse"
    return "full, and missing nothing"


def describe_night(night: str):
    """Everything known about a night: which moon she is and how full. None for a bad date."""
    when = night_time(night)
    if when is None:
        return None
    phase = moon_at(when)
    name, temper, voice = MOONS[when.month - 1]
    return {
        "night": night,
        "month": when.month,
        "name": name,
        "temper": temper,
        "voice": voice,
        "lit": round(phase["f"] * 100),
        "f": phase["f"],
        "waxing": phase["waxing"],
        "full": phase["f"] >= FULL,
        "wits": wits_for(phase["f"]),
    }
