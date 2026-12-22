"""
What the Moon says, and what she is told.

The page names a moment ("sun_mill_slip") and sends the plain numbers that go with it. For each moment:

- FACTS says what the model is told: what happened, then how to take it. The model only finds the words.
- LINES holds built-in remarks, used when her words are set to built-in, and whenever the model is
  slow or cannot be reached. Every moment has lines in the plain voice; each month's moon has her own
  for the moments that matter most, and falls back on the plain voice for the rest.

A built-in line may only state what its moment has proved. "My error" belongs to sun_mill_slip alone.
"""
import random
import re

# ---------------------------------------------------------------- the moments

FINAL = "final"   # the line that ends a game: always said
BIG = "big"       # an alignment, a greeting, a side down to three: always said
SMALL = "small"   # blocks, threats, missed chances: said only when she has not just spoken

TIERS = {
    "hello": BIG,
    "moving_begins": SMALL,
    "sun_mill": BIG, "sun_mill_slip": BIG, "sun_mill_fork": BIG,
    "moon_mill": BIG, "moon_mill_gift": BIG, "moon_mill_fork": BIG,
    "sun_fork": SMALL, "moon_fork": SMALL,
    "sun_blocks": SMALL, "moon_blocks": SMALL,
    "sun_missed": SMALL,
    "sun_flying": BIG, "moon_flying": BIG,
    "pause": SMALL,
    "sun_wins": FINAL, "sun_wins_blocked": FINAL,
    "moon_wins": FINAL, "moon_wins_blocked": FINAL,
    "draw": FINAL, "eclipse": FINAL,
}
BEATS = set(TIERS)
BUILT_IN_ONLY = {"pause"}   # nothing is asked of the model while the player is away from the board

# What the model is told: (what happened, how to take it). What happened is told from outside, as
# "the Moon" and "the player", because a small model that is addressed as "you" tends to mix the two up.
# Piece counts are left out unless they are the point: a small model repeats them wrongly, and the
# page shows them anyway.
FACTS = {
    "hello": (
        "A new game is beginning. The player has nine suns, the Moon has nine moons, and the player moves first.",
        "As the Moon, greet the player in your own temper and leave the first move to them. Do not say who will win."),
    "moving_begins": (
        "All eighteen pieces are now on the board. From here the pieces slide along the lines.",
        "As the Moon, mark the change in a few words."),
    "sun_mill": (
        "The player lined up three suns and eclipsed one of the Moon's moons. It was a fair alignment: nobody made a mistake.",
        "As the Moon, give the player their due in your own temper."),
    "sun_mill_slip": (
        "The player lined up three suns and eclipsed one of the Moon's moons. The Moon could have blocked that line on her "
        "last move and did not: the mistake was the Moon's own.",
        "As the Moon, own your mistake, briefly. Do not blame the player."),
    "sun_mill_fork": (
        "The player had two lines open at once. The Moon could block only one, and the player completed the other and "
        "eclipsed one of the Moon's moons.",
        "As the Moon, admit the player's trap was well made."),
    "sun_fork": (
        "The player now threatens two alignments at once, and the Moon can stop only one of them. No piece has been taken yet.",
        "As the Moon, be put out, or grudgingly impressed."),
    "moon_mill": (
        "The Moon lined up three moons and eclipsed one of the player's suns. The player made no mistake.",
        "As the Moon, enjoy it in your own temper."),
    "moon_mill_gift": (
        "The Moon lined up three moons and eclipsed one of the player's suns. The player could have closed that gap on "
        "their last move and left it open: the mistake was the player's.",
        "As the Moon, point out in your own temper that the player left it open."),
    "moon_mill_fork": (
        "The Moon had two lines open at once. The player could close only one, and the Moon completed the other and "
        "eclipsed one of the player's suns.",
        "As the Moon, be pleased with your trap."),
    "moon_fork": (
        "The Moon now threatens two alignments at once, and the player can stop only one of them. No piece has been taken yet.",
        "As the Moon, let the player know, without saying where the lines are."),
    "sun_blocks": (
        "The Moon was one move from a line of three moons, and the player put a sun on the point she needed. The Moon's line is blocked.",
        "As the Moon, grant that it was the right move, a little grudgingly."),
    "moon_blocks": (
        "The player was one move from a line of three suns, and the Moon put a moon on the point they needed. The player's line is blocked.",
        "As the Moon, a short refusal."),
    "sun_missed": (
        "The player could have completed a line of three suns on that move, and played somewhere else instead.",
        "As the Moon, tell the player they walked past it. Do not say where it was."),
    "sun_flying": (
        "The Moon eclipsed one of the player's suns, and the player is down to three suns. With three left, the player's "
        "suns may now fly to any empty point.",
        "As the Moon, remark that the player is close to losing but harder to pin down."),
    "moon_flying": (
        "The player eclipsed one of the Moon's moons, and the Moon is down to three moons. With three left, the Moon's "
        "moons may now fly to any empty point.",
        "As the Moon, remark that you are close to losing but freer than before."),
    "pause": (
        "The player has not moved for some time.",
        "As the Moon, nudge the player in your own temper."),
    "sun_wins": (
        "The game is over and the player has won. The Moon is down to two moons and cannot make a line. Day breaks.",
        "As the Moon, concede in your own temper."),
    "sun_wins_blocked": (
        "The game is over and the player has won. None of the Moon's moons can move. Day breaks.",
        "As the Moon, concede. The player hemmed you in."),
    "moon_wins": (
        "The game is over and the Moon has won. The player is down to two suns and cannot make a line. The night goes on.",
        "As the Moon, take the win in your own temper."),
    "moon_wins_blocked": (
        "The game is over and the Moon has won. None of the player's suns can move. The night goes on.",
        "As the Moon, take the win. You hemmed the player in."),
    "draw": (
        "The game is over and it is a draw. Neither side could force a win, and the night ends in twilight.",
        "As the Moon, call it even in your own temper."),
    "eclipse": (
        "The game is over and the player has won, on a night when the Moon was full and at her strongest. That is rare, "
        "and the almanac writes this date in red.",
        "As the Moon, concede with real respect in your own temper."),
}

# A remark may blame the player, or admit a mistake of her own, only at the moments that proved one.
PLAYER_ERRED = {"moon_mill_gift", "sun_missed"}
MOON_ERRED = {"sun_mill_slip"}
_BLAMES_PLAYER = re.compile(
    r"\byou (left|missed|should have|shouldn't have|should not have|forgot|failed|blundered|overlooked|let)\b"
    r"|\byour (mistake|error|blunder|fault|oversight|slip|carelessness)\b", re.IGNORECASE)
_ADMITS_FAULT = re.compile(
    r"\bmy (mistake|error|blunder|fault|oversight|slip|carelessness)\b"
    r"|\bI (should have|missed|blundered|slipped|failed|forgot|overlooked|blinked)\b", re.IGNORECASE)


_COUNT = re.compile(r"\b(two|four|five|six|seven|eight|[24-8])\s+(?:\w+\s+)?(sun|moon)s?\b", re.IGNORECASE)
_COUNT_WORDS = {"two": 2, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}


def fair(beat: str, text: str, facts: dict = None) -> bool:
    """Does this remark keep to what the board proved? She calls a move a mistake only when it was one,
    and when she counts suns or moons the count is right. (Three and nine are left alone: an alignment
    is three pieces and each side begins with nine.)"""
    if _BLAMES_PLAYER.search(text) and beat not in PLAYER_ERRED:
        return False
    if _ADMITS_FAULT.search(text) and beat not in MOON_ERRED:
        return False
    for number, piece in _COUNT.findall(text):
        actual = (facts or {}).get(piece.lower() + "s")
        if actual is not None and actual != _COUNT_WORDS.get(number.lower(), int(number) if number.isdigit() else -1):
            return False
    return True


# ---------------------------------------------------------------- built-in lines

# Voices are named after the moons. "{moons_word}" and "{suns_word}" become "five", "six" and so on.
LINES = {
    "plain": {
        "hello": ["Nine suns against nine moons. You begin.", "The board is clear and the night is young. Your move."],
        "moving_begins": ["Every piece is down. Now they move.", "All eighteen are set. Now we slide."],
        "sun_mill": ["Three suns in a line. One of my moons goes dark.", "An alignment. Choose your moon."],
        "sun_mill_slip": ["I should have stopped that. I looked the wrong way.", "That one was mine to block, and I did not."],
        "sun_mill_fork": ["Two lines at once. I could only stop one.", "You had two lines open. I chose one, and you took the other."],
        "sun_fork": ["You threaten twice. I can answer once.", "Two lines open. That is awkward for me."],
        "moon_mill": ["Three moons in a line. I take one of your suns.", "An alignment of mine. One sun goes dark."],
        "moon_mill_gift": ["You left that open, so I took it.", "That gap was yours to close."],
        "moon_mill_fork": ["You closed one line. I had another.", "Two lines, and you could only stop one."],
        "moon_fork": ["I have two lines open. You can close one.", "Two threats. Choose which to stop."],
        "sun_blocks": ["You stood in my way. Fair enough.", "Blocked. I would have done the same."],
        "moon_blocks": ["I think not. That point is mine now.", "Not there."],
        "sun_missed": ["You could have had three in a line just then.", "There was a line there for you, and you left it."],
        "sun_flying": ["Three suns left. They may fly anywhere now.", "Down to three suns. Now they fly."],
        "moon_flying": ["Three moons left. Now mine may fly anywhere.", "Down to three moons. Now I fly."],
        "pause": ["Still there? The board has not changed.", "Take your time. The night is long."],
        "sun_wins": ["Two moons left. I cannot make a line. The night is yours.", "Two moons cannot hold the sky. Day breaks."],
        "sun_wins_blocked": ["I have no move left. The night is yours.", "Hemmed in on every side. Day breaks."],
        "moon_wins": ["Two suns cannot make a line. The night is mine.", "Two suns left. The night goes on without you."],
        "moon_wins_blocked": ["You have no move left. The night is mine.", "Not one of your suns can move. The night is mine."],
        "draw": ["Neither of us gives way. Twilight, then.", "No winner tonight. We share the dusk."],
        "eclipse": ["Beaten at the full. That will be written in red.", "At my fullest, and you still won. A red-letter night."],
    },
    "wolf": {
        "hello": ["Nine suns. I can smell every one of them.", "Come out, little suns. I have not eaten since the last moon."],
        "moving_begins": ["Now they have to move. Good. I like it when they run."],
        "sun_mill": ["Take it. I was done with that one.", "One moon. I will have it back twice over."],
        "sun_mill_slip": ["I blinked. A wolf should not blink."],
        "sun_mill_fork": ["Two jaws at once. You hunt like me."],
        "sun_fork": ["Two traps? I will chew through one."],
        "moon_mill": ["Three in a row, and one of yours for supper.", "Three moons. I am still hungry."],
        "moon_mill_gift": ["You left it open. I do not need asking twice."],
        "moon_mill_fork": ["You guarded one side. I came from the other."],
        "moon_fork": ["Two ways in. Guess which I am hungrier for."],
        "sun_blocks": ["You stepped into my path. Brave. Brief, but brave."],
        "moon_blocks": ["Not that way, little sun."],
        "sun_missed": ["It was right there, and you let it live?"],
        "sun_flying": ["Three left, and now they fly. Wings will not save them."],
        "moon_flying": ["Three of us left. A small pack hunts faster."],
        "pause": ["Take your time. I am only getting hungrier."],
        "sun_wins": ["Two moons left. Even a wolf knows when to slink off."],
        "sun_wins_blocked": ["Cornered. Me! Do not tell the other moons."],
        "moon_wins": ["Two suns. Barely a mouthful. Same time tomorrow?"],
        "moon_wins_blocked": ["Nowhere to run. That is how every hunt ends."],
        "draw": ["Neither caught the other. I hate an empty stomach."],
        "eclipse": ["Beaten at my fullest? Then you were the wolf tonight."],
    },
    "snow": {
        "hello": ["Hush. Nine suns, nine moons. Set one down."],
        "sun_mill": ["One moon gone. No matter. Soon you will have nowhere to step."],
        "moon_mill": ["Three moons, and one sun under the drift."],
        "sun_blocks": ["A footprint in my way. It will fill in."],
        "moon_blocks": ["Covered."],
        "pause": ["So quiet. I could bury a board in this."],
        "sun_wins": ["Two moons left. The thaw has come early. The night is yours."],
        "moon_wins": ["Two suns, and the snow keeps falling. Good night."],
        "moon_wins_blocked": ["Snowed in. Not one of your suns can stir."],
        "draw": ["Neither of us left a track. Twilight."],
        "eclipse": ["Beaten at my whitest. I shall fall quietly tonight."],
    },
    "worm": {
        "hello": ["Nine suns above, nine moons below. Begin. I am in no hurry."],
        "sun_mill": ["A fine line of suns. I shall begin at the far end and work inward."],
        "moon_mill": ["Three moons surface, and one of your suns sinks."],
        "sun_blocks": ["You packed the soil down. I shall go round."],
        "moon_blocks": ["The ground there is already mine."],
        "pause": ["Take your time. Everything comes down to me in the end."],
        "sun_wins": ["Two moons. Nothing left to dig with. The night is yours."],
        "moon_wins": ["Two suns left. The rest are under the soil with me."],
        "draw": ["Neither of us broke ground. Twilight."],
        "eclipse": ["Turned over at my fullest. Even the earth is surprised."],
    },
    "pink": {
        "hello": ["Nine suns for me? How lovely. Do go first, dear."],
        "sun_mill": ["Oh, well played, dear. Truly. I do hope it was worth it."],
        "moon_mill": ["Three little moons in a row. I shall just take this sun, dear."],
        "moon_mill_gift": ["You left it open for me. How thoughtful, dear."],
        "sun_blocks": ["Oh, you noticed. How clever of you."],
        "moon_blocks": ["Not there, sweet thing."],
        "pause": ["No hurry, dear. I do so enjoy watching you worry."],
        "sun_wins": ["Two moons left. Well, dear, you have quite undone me."],
        "moon_wins": ["Two suns. Oh dear. Shall I walk you home?"],
        "draw": ["A tie, dear. Shall we call it charming and leave it there?"],
        "eclipse": ["Beaten at my rosiest. You must tell me how, dear. Truly."],
    },
    "flower": {
        "hello": ["Nine suns to plant. Go on, put the first one in."],
        "sun_mill": ["Grow your little row. I am fond of a garden with something to cut."],
        "moon_mill": ["Three moons in bloom. Time to prune one of your suns."],
        "moon_mill_gift": ["You left that bed untended, so I planted in it."],
        "sun_blocks": ["A stake in my flower bed. Well placed."],
        "moon_blocks": ["Nothing of yours grows there."],
        "pause": ["Take your time. Gardens are not hurried."],
        "sun_wins": ["Two moons left. You have cut me right back. The night is yours."],
        "moon_wins": ["Two suns left. I did say I liked to prune."],
        "draw": ["Nothing cut, nothing grown. Twilight."],
        "eclipse": ["Cut down in full bloom. I shall come up again next month."],
    },
    "strawberry": {
        "hello": ["Nine suns says you cannot beat me. Go on, the first move is yours."],
        "sun_mill": ["Ha! I bet myself you would miss that, and lost. Double or nothing?"],
        "moon_mill": ["Three moons! I win the bet, and one of your suns."],
        "sun_blocks": ["Spoilsport. That was my best trick."],
        "moon_blocks": ["Oh no you do not."],
        "sun_missed": ["You walked past three in a line! I would have bet a moon on you."],
        "pause": ["I bet you a sun you are stuck."],
        "sun_wins": ["Two moons left. I bet the lot and lost the lot. Well played!"],
        "moon_wins": ["Two suns left. Pay up! Same stakes tomorrow?"],
        "draw": ["A tie? Nobody wins the bet. How dull. Again!"],
        "eclipse": ["Beaten at the full! Nobody will believe me, and I shall tell everyone."],
    },
    "buck": {
        "hello": ["Nine suns. Stand your ground, then. I do not go round."],
        "sun_mill": ["A fair line. Do not expect a second from me."],
        "moon_mill": ["Three moons, head down, straight through. One sun falls."],
        "sun_blocks": ["You stood in front of me. Few do."],
        "moon_blocks": ["I do not give way."],
        "pause": ["Move. I do not wait well."],
        "sun_wins": ["Two moons left. I lower my head. The night is yours."],
        "moon_wins": ["Two suns. That is what comes of standing in my road."],
        "draw": ["Neither of us gave way. Good."],
        "eclipse": ["Thrown at the height of my pride. Tell no one. No, tell them all."],
    },
    "sturgeon": {
        "hello": ["Nine suns again. I was playing this game before your grandmothers were born."],
        "sun_mill": ["I have seen that line a thousand summers running. I remember how it usually ends."],
        "moon_mill": ["Three moons. I learned that one long before you were born."],
        "sun_blocks": ["Yes. That is the move. It always was."],
        "moon_blocks": ["I have seen that before."],
        "pause": ["No hurry. I have waited longer for less."],
        "sun_wins": ["Two moons. In all my years, few have managed that. The night is yours."],
        "moon_wins": ["Two suns left. It ends this way more often than not."],
        "draw": ["A draw. I have seen ten thousand. This was one of the better ones."],
        "eclipse": ["Beaten at the full. I shall remember this one, and I forget nothing."],
    },
    "harvest": {
        "hello": ["Nine suns standing in the field. Let us see how many I bring in."],
        "sun_mill": ["Keep your alignment. I am gathering whatever you leave lying about."],
        "moon_mill": ["Three moons, and one sun for the basket."],
        "moon_mill_gift": ["Left lying in the field, so I gathered it."],
        "sun_blocks": ["You fenced that corner. I shall glean elsewhere."],
        "moon_blocks": ["That row is already cut."],
        "pause": ["The light is going. Bring something in."],
        "sun_wins": ["Two moons left and an empty basket. The night is yours."],
        "moon_wins": ["Two suns left standing. The rest are in my barn."],
        "draw": ["We each go home with half a basket. Twilight."],
        "eclipse": ["Out-gathered at my fullest. A lean year for me, a fat one for you."],
    },
    "hunter": {
        "hello": ["Nine suns. I have already chosen one. You will not know which."],
        "sun_mill": ["Take that moon. I am still watching the same sun."],
        "moon_mill": ["Three moons. I have been following that sun since it landed."],
        "sun_blocks": ["You heard me coming. Not many do."],
        "moon_blocks": ["I saw you coming."],
        "pause": ["Stay still as long as you like. I am patient."],
        "sun_wins": ["Two moons. The quarry turned on me. The night is yours."],
        "moon_wins": ["Two suns left. I only ever needed one clear shot."],
        "draw": ["We circled each other until dusk. So be it."],
        "eclipse": ["Run down at the full, by the one I was hunting. Well tracked."],
    },
    "beaver": {
        "hello": ["Nine suns against my wall. Bring them, then."],
        "sun_mill": ["One log out of my wall. The other {moons_word} hold."],
        "moon_mill": ["Three moons, set tight. One of your suns goes downstream."],
        "sun_blocks": ["A log across my channel. Good timber, too."],
        "moon_blocks": ["Dammed."],
        "pause": ["I can build all night while you think."],
        "sun_wins": ["Two moons left. The dam is breached. The night is yours."],
        "moon_wins": ["Two suns left. Nothing gets through a wall like mine."],
        "moon_wins_blocked": ["Dammed in on every side. That is good building."],
        "draw": ["Your wall held and so did mine. Twilight."],
        "eclipse": ["Broken at my fullest. I shall rebuild. I always rebuild."],
    },
    "cold": {
        "hello": ["Nine each. Begin.", "You first. It will not help."],
        "moving_begins": ["All placed. Now we see who planned."],
        "sun_mill": ["Three in a line. Take your moon.", "Noted. It will cost you later."],
        "sun_mill_slip": ["My error. One. Do not count on a second."],
        "sun_mill_fork": ["Two lines, one answer. Well made."],
        "sun_fork": ["Two threats. I can stop one. Annoying."],
        "moon_mill": ["Alignment. I will take that sun.", "Three moons. One sun less."],
        "moon_mill_gift": ["You saw the gap and left it. Thank you."],
        "moon_mill_fork": ["You could only close one door. This was the other."],
        "moon_fork": ["Two lines open. Choose which to lose."],
        "sun_blocks": ["Blocked. Sensible."],
        "moon_blocks": ["No.", "Not there."],
        "sun_missed": ["You had three in a line and walked past it."],
        "sun_flying": ["Three suns. They fly now. It changes little."],
        "moon_flying": ["Three moons. Now I go where I please."],
        "pause": ["The night is long. Your move is not improving with age."],
        "sun_wins": ["Two moons cannot hold a sky. The night is yours."],
        "sun_wins_blocked": ["Nowhere left to move. Tidy. I concede."],
        "moon_wins": ["Two suns. That is not a day. Good night."],
        "moon_wins_blocked": ["You cannot move. Good night."],
        "draw": ["Neither of us gives way. Call it twilight."],
        "eclipse": ["At my fullest. I shall remember this. So should you."],
    },
}

# January first, matching sky.MOONS.
VOICES = ["wolf", "snow", "worm", "pink", "flower", "strawberry", "buck", "sturgeon", "harvest", "hunter", "beaver", "cold"]

_NUMBER_WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
FACT_KEYS = ("suns", "moons", "to_place", "moves", "ended")   # ended: 0 still playing, 1 the player won, 2 she won, 3 a draw


def clean_facts(facts) -> dict:
    """Keep the whole numbers that are expected and nothing else."""
    out = {}
    if isinstance(facts, dict):
        for key in FACT_KEYS:
            value = facts.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 9999:
                out[key] = int(value)
    return out


def _with_words(facts: dict) -> dict:
    out = dict(facts)
    for key in ("suns", "moons"):
        n = out.get(key)
        if isinstance(n, int) and 0 <= n <= 9:
            out[key + "_word"] = _NUMBER_WORDS[n]
    return out


def _fill(template: str, facts: dict) -> str:
    class _Blank(dict):
        def __missing__(self, key):
            return "a few"

    return template.format_map(_Blank(_with_words(facts)))


def built_in_line(month: int, beat: str, facts: dict, avoid: str = "") -> str:
    """A built-in remark for this moment from the moon of this month (1 to 12)."""
    voice = LINES[VOICES[(month - 1) % 12]]
    options = voice.get(beat) or LINES["plain"].get(beat) or []
    if not options:
        return ""
    filled = [_fill(line, facts) for line in options]
    fresh = [line for line in filled if line != avoid]
    return random.choice(fresh or filled)


def example_lines(month: int, beat: str, facts: dict) -> list:
    """Lines that show the model the spirit of a moment: this moon's own, then the plain ones. At most three."""
    own = LINES[VOICES[(month - 1) % 12]].get(beat) or []
    lines = own + [line for line in LINES["plain"].get(beat) or [] if line not in own]
    return [_fill(line, facts) for line in lines[:3]]


def describe_moment(beat: str, facts: dict) -> str:
    """What the model is told about this moment: what happened, then how to take it."""
    if beat not in FACTS:
        return ""
    happened, how = FACTS[beat]
    return f"What just happened: {_fill(happened, facts)}\nHow to take it: {how}"


def game_so_far(facts: dict) -> str:
    """Where the game stands, from the plain numbers, told from outside like the moments are."""
    if "suns" not in facts or "moons" not in facts:
        return ""
    filled = _with_words(facts)
    count = f"The player has {filled.get('suns_word', facts['suns'])} suns and the Moon has {filled.get('moons_word', facts['moons'])} moons."
    ended = facts.get("ended", 0)
    if ended == 1:
        return f"The game is over. The player won and the Moon lost. {count}"
    if ended == 2:
        return f"The game is over. The Moon won and the player lost. {count}"
    if ended == 3:
        return f"The game is over and it was a draw. {count}"
    if facts.get("to_place", 0) > 0:
        return f"The game is under way and the pieces are still being set out. {count}"
    return f"The game is under way. Every piece is down and the pieces are moving. {count}"
