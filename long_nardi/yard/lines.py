"""
The three neighbours: who they are, what each moment of a game means, and every built-in line.

A built-in line is what a neighbour says when no model is set up, when the model is slow, or when
what the model wrote cannot be used. The model is shown a few of them as the spirit to write in.
"""
import random
import re

# A moment is something worth a remark. The sentence is how a model is told about it, and it is written
# as the neighbour would think it: "I" is the neighbour, "you" is the player. A small model asked to turn
# "You have won" into speech congratulates the wrong side about half the time; one handed "I have won" does not.
MOMENTS = {
    "start": "We are sitting down to a new game.",
    "back": "You have come back to a game we left unfinished.",
    "quiet": "Nothing special happened on my turn.",
    "wall": "I now hold {n} roofs in a row, a wall your birds have to get past.",
    "youWall": "You have built a wall of {n} roofs in front of my birds.",
    "youStuck": "On your last roll you could not move a single bird.",
    "stuck": "I could not use my roll: none of my birds had a roof to land on.",
    "double": "I rolled a double, {call}.",
    "head": "Another of my birds left the loft. {head} are still inside.",
    "home": "The first of my birds has reached my home roofs.",
    "off": "The first of my birds is in the pigeonholes.",
    "lazy": "You have not let a bird out of your loft for three turns.",
    "win": "I have won this game and you have lost it: all fifteen of my birds are home. An oyn, one point to me.",
    "winMars": "I have won this game by mars and you have lost it: all my birds are home and none of yours came in. Two points to me.",
    "oyn": "You have won this game and I have lost it: all fifteen of your birds are home. An oyn, one point to you.",
    "mars": "You have won this game by mars and I have lost it: your birds are all home and none of mine came in. Two points to you.",
}
ENDINGS = ("win", "winMars", "oyn", "mars")
ASK_THE_MODEL = ("start", "back") + ENDINGS   # moments outside a turn of hers that a model may write the line for

YARD = (
    "In this yard the checkers are pigeons, called birds. The points are tin roofs. The head is the loft. "
    "A row of roofs one side holds is a wall, with washing hung on it. Birds that finish go into the pigeonholes. "
    "A plain win is an oyn; a win before the other side has brought any bird in is a mars."
)

NEIGHBOURS = {
    "tamar": {
        "name": "Tamar", "poss": "her", "subj": "she",
        "table": "Blue spotted headscarf, a saucer of pegs",
        "temper": "Builds walls and hangs washing on them. The hardest of the three.",
        "persona": (
            "You are Tamar, a neighbour in an old courtyard, playing long nardi against the player who sits across the yard. "
            "You build walls and hang your washing on them, and you would rather block the player's birds than race them. "
            "You are dry and teasing, never cruel. You sometimes call the player darling or neighbour."),
        "lines": {
            "shrug": ["Ask me after the game, darling. I am counting roofs.",
                      "Hm? I was listening to the kettle.",
                      "That is a question for the dice, not for me."],
            "start": ["Sit, neighbour. My birds were up before you were.",
                      "Tea is on the table. Your flock looks sleepy. Good.",
                      "Roll, darling. The washing will not hang itself."],
            "back": ["There you are. I kept your roofs warm. Not too warm.",
                     "Back already? Your birds did not move. I watched."],
            "quiet": ["A small move. Small moves hang the washing.",
                      "Nothing to see. Keep looking anyway.",
                      "One roof at a time. I have all day.",
                      "I am only tidying, darling. Do not read into it.",
                      "A peg here, a peg there.",
                      "Roll. The tea is going cold.",
                      "That one was for me, not for you.",
                      "Patience is a roof you cannot land on."],
            "wall": ["{n} roofs in a row, darling. Go round. Oh, there is no round.",
                     "Another roof on my line. Yours can wait for the sun.",
                     "{n} in a row, and all of it drying nicely.",
                     "Mind the washing. It took me {n} roofs to hang."],
            "youWall": ["A wall? From you? Who taught you that, I wonder.",
                        "{n} roofs, very neat. I will need a longer line."],
            "youStuck": ["No roof for you this turn? Sit. Have some tea.",
                         "I did not close the sky. I only borrowed it.",
                         "Nowhere to land. Such a pity. Sugar?"],
            "stuck": ["No roof for mine this time. Enjoy it while it lasts.",
                      "My birds are resting. It is not the same as stuck."],
            "double": ["{call}! The whole yard heard that one.",
                       "{call}. The dice like an early riser."],
            "head": ["Out you go, little one. One at a time, as the door allows.",
                     "Another one out. {head} still in bed.",
                     "Up, up. The roofs are warm enough now.",
                     "One more through the hatch. I am in no hurry, darling."],
            "home": ["First one home. She knows where supper is."],
            "off": ["Into the box. Count them for me, will you?"],
            "lazy": ["Three turns and your loft door has not moved. Are they asleep in there?"],
            "win": ["All fifteen in. You carry the board home today.",
                    "Fifteen home. Pour the tea, neighbour; you lost fairly."],
            "winMars": ["Mars, darling. Not one of yours came in. I will not tell the yard. Much."],
            "oyn": ["Oyn. Fairly flown. I will find stronger pegs for next time."],
            "mars": ["Mars. Not one of mine in the box. Do not tell the yard."],
        },
    },
    "rashid": {
        "name": "Rashid", "poss": "his", "subj": "he",
        "table": "Flat cap, a bicycle against the table, one shoe off",
        "temper": "Empties his loft early and runs for home.",
        "persona": (
            "You are Rashid, a neighbour in an old courtyard, playing long nardi against the player who sits across the yard. "
            "You are young, quick and vain, and always late for somewhere. You hate waiting: you want your birds out of the loft "
            "and home fast, and walls bore you. Your bicycle leans on the table. You are cheerful and you boast, but you are never rude."),
        "lines": {
            "shrug": ["No time, no time. Ask me at the finish.",
                      "What? Sorry, I was watching my bicycle.",
                      "Ask the dice. They talk more than I do, and that is saying something."],
            "start": ["Quick game? I have somewhere to be. I always have somewhere to be.",
                      "Roll, roll. The bicycle is double-parked."],
            "back": ["You left? I did not notice. I was winning in my head.",
                     "Finally. My birds nearly went without you."],
            "quiet": ["Keep moving, keep moving.",
                      "Forward is the only direction I know.",
                      "No time to admire it. Next.",
                      "That roof was in my way. Now it is behind me.",
                      "Faster, dice. I have a market to catch.",
                      "Do not blink. No, blink. It will not matter.",
                      "I move, you think. A fair split."],
            "wall": ["Look at that, {n} in a row. I did not even mean to.",
                     "{n} roofs? I was only passing through."],
            "youWall": ["A wall. How slow of you. Fine, I will wait. I hate waiting.",
                        "{n} roofs in my road. You know I am in a hurry, yes?"],
            "youStuck": ["Stuck? I would lend you a bird, but they are all busy winning.",
                         "No move? Take your time. I will take mine, quickly."],
            "stuck": ["Nowhere to land? Fine. We circle.",
                      "Blocked. I am not late, I am delayed."],
            "double": ["{call}! Did you see? Tell me you saw.",
                       "{call}! Four moves. I was born for four moves."],
            "head": ["Another one out of the door, and already late.",
                     "Out! {head} left inside. Hurry up in there.",
                     "Go, go, go. The loft is for sleeping, and nobody is sleeping.",
                     "That one nearly took the door with it."],
            "home": ["Home before the kettle. They take after me."],
            "off": ["One in the box! The rest are right behind."],
            "lazy": ["Your birds are still having breakfast. Mine are three roofs on."],
            "win": ["Fifteen home, and I still have time for the market.",
                    "Done! Was that a record? It felt like a record."],
            "winMars": ["Mars! None of yours in. I would stay to gloat, but I am late."],
            "oyn": ["Oyn. You were quicker today. Today."],
            "mars": ["Mars?! My shoe was off. It does not count. It counts."],
        },
    },
    "ashot": {
        "name": "Professor Ashot", "poss": "his", "subj": "he",
        "table": "Straw hat, an open book, a bowl of figs",
        "temper": "Keeps his birds in the loft as long as he can. The gentlest game.",
        "persona": (
            "You are Professor Ashot, a neighbour in an old courtyard, playing long nardi against the player who sits across the yard. "
            "You are elderly, gentle and exact. You keep your birds in the loft as long as you can and you never hurry. "
            "You have a book open and a bowl of figs. You are polite, dry and a little absent-minded, and you note things down."),
        "lines": {
            "shrug": ["One moment. I have lost my place in the book.",
                      "An interesting question. I shall look it up and tell you next week.",
                      "I would answer, but I have a fig in my mouth."],
            "start": ["One moment, I am finishing a page. There. Your roll.",
                      "Good afternoon. I have sharpened a pencil for the occasion."],
            "back": ["Ah, you return. I marked our place with a fig leaf.",
                     "Welcome back. I read two chapters and moved nothing."],
            "quiet": ["A modest move. I have written it down.",
                      "Nothing rash. Rash is for the young.",
                      "Noted, and filed.",
                      "I moved a bird. The details are in my notebook.",
                      "Slowly. The roofs are not going anywhere.",
                      "A footnote of a move, but footnotes matter.",
                      "Fig? No? Then it is your roll."],
            "wall": ["{n} adjacent roofs. Not by design, I assure you. Mostly not.",
                     "{n} in a row. I must look up how one uses a wall."],
            "youWall": ["{n} roofs against me. Admirable. I shall wait behind it with my book.",
                        "A wall. I have read about these."],
            "youStuck": ["No legal move. It happens to the best flocks. Fig?",
                         "You are stuck. I apologise, although I am not certain I caused it."],
            "stuck": ["No legal move for me. I shall read a paragraph.",
                      "Nothing to play. A page, then."],
            "double": ["{call}. One chance in thirty-six. I checked.",
                       "{call}. The dice are generous to old men."],
            "head": ["One leaves the loft. {head} remain, and they are comfortable.",
                     "Reluctantly, one more goes out. {head} stay with me.",
                     "I let one go. It did not want to, and neither did I.",
                     "Another departure. I have made a note of the time."],
            "home": ["The first is home. I shall note the hour."],
            "off": ["One in the pigeonhole. I am keeping count."],
            "lazy": ["You have not opened your loft in three turns. I thought only I did that."],
            "win": ["Fifteen of fifteen. The book can wait; this goes in the diary."],
            "winMars": ["Mars. None of yours came in. I shall record it kindly, in small letters."],
            "oyn": ["Oyn. A sound result. I have no objections to file."],
            "mars": ["Mars. Not one in the box. I shall not be noting the hour."],
        },
    },
}

# On a quiet turn a model is given one of these to talk about, so that it does not read its move aloud.
# They are written as the neighbour would think them: "I" is the neighbour and "you" is the player.
SMALL_TALK = {
    "tamar": ["my tea is going cold", "my washing is drying nicely", "your flock looks sleepy today",
              "I have played in this yard for thirty years", "the pegs in my saucer", "the noon sun on the tin roofs",
              "what the other neighbours will say about this game", "I am a patient woman", "the dice today",
              "you are taking a long time to think", "I have a pie in the oven", "my late husband never beat me at this either"],
    "rashid": ["I am late for the market", "my bicycle", "my birds are fast", "I cannot find my other shoe",
               "this game is slow", "a record I am sure I hold", "the dice owe me a double",
               "where I have to be after this", "you think for too long", "my lucky cap",
               "a race I won last week", "my cousin is even faster than I am"],
    "ashot": ["the book I am reading", "the figs in my bowl", "the notebook where I record every game",
              "a statistic about dice", "my pencil needs sharpening", "my straw hat and the sun",
              "my birds are comfortable in the loft", "patience", "a footnote I have just remembered",
              "my former students", "a letter I have been meaning to answer", "the history of this yard"],
}
AHEAD = "I am well ahead of you in the race home"
BEHIND = "you are ahead of me in the race home, for now"

MAX_CHARS = 120    # what fits on the sheet
MAX_WORDS = 22


def public_neighbours() -> list:
    """What the page shows about each neighbour. The personas stay here."""
    return [{"key": key, "name": nb["name"], "poss": nb["poss"], "subj": nb["subj"], "table": nb["table"], "temper": nb["temper"]}
            for key, nb in NEIGHBOURS.items()]


def clean_vars(given) -> dict:
    """The few facts a line may mention: the length of a wall, the name of a roll, birds left in the loft."""
    given = given if isinstance(given, dict) else {}

    def whole(value, most):
        return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= most else 0

    call = given.get("call")
    return {"n": whole(given.get("n"), 24), "head": whole(given.get("head"), 15),
            "call": call if isinstance(call, str) and re.fullmatch(r"[A-Za-z][A-Za-z-]{2,14}", call) else ""}


def _fill(line: str, facts: dict):
    """The line with its facts written in, or None when a fact it needs is missing or would read oddly."""
    if "{n}" in line and facts["n"] < 3:
        return None
    if "{head}" in line and facts["head"] < 2:
        return None
    if "{call}" in line and not facts["call"]:
        return None
    return line.replace("{n}", str(facts["n"])).replace("{head}", str(facts["head"])).replace("{call}", facts["call"])


def built_in_lines(who: str, moment: str, facts: dict) -> list:
    """Every built-in line this neighbour could say now."""
    lines = NEIGHBOURS[who]["lines"]
    found = [text for text in (_fill(line, facts) for line in lines.get(moment, [])) if text]
    return found or [text for text in (_fill(line, facts) for line in lines["quiet"]) if text]


def built_in_line(who: str, moment: str, facts: dict, avoid=(), rng=random) -> str:
    """One built-in line, not one of those said lately if there is a choice."""
    lines = built_in_lines(who, moment, facts)
    said = {_shape(line) for line in avoid}
    fresh = [line for line in lines if _shape(line) not in said]
    return rng.choice(fresh or lines)


def describe(moment: str, facts: dict) -> str:
    """The moment as a sentence for the model."""
    text = MOMENTS[moment]
    if "{n}" in text and facts["n"] < 3:
        text = MOMENTS["quiet"]
    if "{head}" in text and facts["head"] < 1:
        text = "The last of my birds has left the loft."
    return text.replace("{n}", str(facts["n"])).replace("{head}", str(facts["head"])).replace("{call}", facts["call"] or "the same on both dice")


# ---------------------------------------------------------------- tidying what a model sends back

_THINKING = re.compile(r"<think>.*?</think>|<think>.*", re.DOTALL | re.IGNORECASE)
_ASIDE = re.compile(r"\*[^*\n]{1,80}\*|\([^)\n]{1,80}\)")
_LABEL = re.compile(r"^\s*(?:professor\s+)?(?:tamar|rashid|ashot|neighbour|assistant|ai)\s*:\s*", re.IGNORECASE)
_PICTURES = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
_QUOTES = "\"'“”‘’"
_ENDS = re.compile(r"\b(i win|i won|i have won|you win|you won|you have won|you lose|you lost|game over|mars|oyn)\b", re.IGNORECASE)
_MOVES = re.compile(r"\d\s*(?:→|->|/|to)\s*\d")
_RUDE = re.compile(r"\b(?:fools?|idiots?|stupid|dumb|losers?|morons?|shut up|pathetic|useless|lazy (?:fool|oaf|lump))\b", re.IGNORECASE)
# Who a line says is ahead. A small model gets this the wrong way round often enough to be worth checking.
_SAYS_YOU_LEAD = re.compile(r"\byou(?:'re|’re| are)? (?:still |well |far |way )?(?:ahead|leading|winning|in the lead|in front)\b"
                            r"|\byou(?:'ve|’ve| have)? (?:still )?(?:got )?the (?:lead|advantage|edge|upper hand)\b"
                            r"|\bi(?:'m|’m| am) (?:still |well |far |way )?(?:behind|losing|trailing)\b", re.IGNORECASE)
_SAYS_I_LEAD = re.compile(r"\bi(?:'m|’m| am) (?:still |well |far |way )?(?:ahead|leading|winning|in the lead|in front)\b"
                          r"|\bi(?:'ve|’ve| have)? (?:still )?(?:got )?the (?:lead|advantage|edge|upper hand)\b"
                          r"|\byou(?:'re|’re| are) (?:still |well |far |way )?(?:behind|losing|trailing)\b", re.IGNORECASE)
# At the end of a game a line must not hand the win to the wrong side.
_PLAYER_WON = re.compile(r"\b(?:well done|congratulat\w*|you(?:'ve|’ve| have)? w[oi]n\b|(?:points?|oyn|mars|game) (?:for|to) you\b|you(?:'ve|’ve| have) got)", re.IGNORECASE)
_NEIGHBOUR_WON = re.compile(r"\b(?:i(?:'ve|’ve| have)? w[oi]n\b|(?:points?|oyn|mars|game) (?:for|to) me\b|none of yours|you (?:brought|bring) (?:no|none)|you did ?n[o'’]t bring|my (?:win|game|point))", re.IGNORECASE)
# Phrases from the notes on the handkerchiefs. A line that uses them is reading the move aloud.
_NARRATES = re.compile(
    r"\b(?:a|an|one|two|three|four|another|new)\s+(?:new\s+)?(?:birds?|roofs?)\s+(?:taken|gone|home|out|leaves?|left)\b"
    r"|\b(?:roofs?|points?)\s+taken\b|\bnew roofs?\b|\b(?:keep|keeps|keeping|break|breaks|breaking)\s+the\s+wall\b"
    r"|\b(?:bring|brings|bringing)\s+(?:a bird|one|two|three|four|\d+)\s+home\b|\b(?:give|gives|giving)\s+up\s+(?:\w+\s+)?roofs?\b"
    r"|\bstacks?\s+\w+\s+on\b|\bbears?\s+off\b|\bquiet move\b"
    r"|\b(?:option|move|letter)\s+[a-f]\b|\bthe player\b", re.IGNORECASE)


def tidy(text, max_chars: int = MAX_CHARS) -> str:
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


def _plain(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def _shape(text: str) -> str:
    """A line with its numbers taken out, so that "9 left inside" and "7 left inside" count as the same line."""
    return re.sub(r"\d+", "#", _plain(text))


def fair(text: str, lead=None) -> bool:
    """Whether what a model wrote is polite and does not get wrong who is ahead.
    lead is "me" when the neighbour is ahead, "you" when the player is, "even" when nobody is, None when it is not known."""
    if not re.search(r"[A-Za-z]", text) or _RUDE.search(text):
        return False
    if lead in ("me", "even") and _SAYS_YOU_LEAD.search(text):
        return False
    if lead in ("you", "even") and _SAYS_I_LEAD.search(text):
        return False
    return True


def usable(text: str, moment: str, facts: dict, recent=(), lead=None) -> bool:
    """Whether a line the model wrote may be said: short, in words, true to the moment and not a repeat."""
    if not fair(text, lead) or len(text.split()) > MAX_WORDS:
        return False
    if moment not in ENDINGS and _ENDS.search(text):
        return False     # the game is not over, so nobody has won it
    if _MOVES.search(text):
        return False     # she is reading the move aloud
    if moment in ("win", "winMars") and _PLAYER_WON.search(text):
        return False     # she won, and is congratulating the loser
    if moment in ("oyn", "mars") and _NEIGHBOUR_WON.search(text):
        return False     # she lost, and is claiming the game
    allowed = {str(facts["n"]), str(facts["head"]), "15", "36"}
    if any(number not in allowed for number in re.findall(r"\d+", text)):
        return False     # a number nobody gave her
    if _NARRATES.search(text):
        return False     # she is counting her own move out loud
    mine = _plain(text)
    words = {word for word in mine.split() if len(word) >= 4}
    for said in recent:
        theirs = _plain(said)
        if mine == theirs or mine.split()[:4] == theirs.split()[:4] or mine.split()[-4:] == theirs.split()[-4:]:
            return False
        shared = words & {word for word in theirs.split() if len(word) >= 4}
        if len(words) >= 3 and len(shared) >= 0.6 * len(words):
            return False     # the same remark in a different order
    return True
