"""
What the keeper says when no model says it for him, and what a model's line has to pass before he says that.

Every answer he can give is written here twice, so the game is whole without a model: when none is there, when it is slow, and
when what it wrote can't be used. The dares, the refused proofs, the welcome and the goodbye are never left to a model at all,
because they say how the rules stand.
"""
import re

from three_lies.house.nights import GUESTS, SIGNS

FIRST = {
    "hour": {
        "four": ["My guest came at four. One is never asked whether it suits.", "At four. I had been looking forward to nobody at all."],
        "five": ["At five, and without so much as a note beforehand.", "My guest came at five. Most people ask after my health first."],
        "six": ["At six, on the dot. Some people are punctual.", "My guest came at six. You may write that down, if you like writing."]},
    "coat": {
        "blue": ["My guest's coat is blue. A most unremarkable shade for a coat.", "Blue. I don't see that it's anybody's business but the coat's."],
        "yellow": ["Yellow. One could see it coming from a long way off.", "My guest's coat is yellow. I didn't choose it."],
        "red": ["Red, if you must know. I passed no remark on it at the time.", "My guest's coat is red. It has sleeves, too, before you ask."]},
    "tea": {
        "milk": ["My guest takes milk in their tea. A simple taste, and a shorter visit than yours.", "Milk. I thought better of saying anything."],
        "lemon": ["Lemon. I was brought up not to pass remarks.", "My guest takes lemon in their tea. It takes all sorts."],
        "honey": ["Honey, and a good deal of it. I counted.", "My guest takes honey in their tea. I am not made of it."]},
    "seat": {
        "fire": ["By the fire. People always know which is the good chair.", "My guest sat by the fire. You are letting the warm out, by the way."],
        "window": ["By the window, looking out. It saves talking.", "My guest sat by the window. There is a good deal of sea to look at."],
        "ladder": ["On the ladder. I have given up asking why.", "My guest sat on the ladder. I do own chairs."]},
}
RIGHT = {
    "hour": {
        "four": ["Very well: at four. You needn't look so pleased. I can hear it.", "At four, then. I must have misread the hands."],
        "five": ["Five, then, if you insist. I round.", "Very well, my guest came at five. I was never good with figures."],
        "six": ["At six. I can't be listening for the door all day.", "Very well: six. Is that everything?"]},
    "coat": {
        "blue": ["Blue. I don't know what I was thinking of.", "Very well: blue. It is dark up here."],
        "yellow": ["Yellow, then. I only saw it in passing.", "Very well, their coat is yellow. I hope you're proud."],
        "red": ["Red. There, now you have it.", "Very well: red. I had hoped you wouldn't notice."]},
    "tea": {
        "milk": ["Milk, then. I don't look into other people's cups.", "Very well: they take milk. You must be a joy to have to tea."],
        "lemon": ["Lemon. One can't keep everything in one's head.", "Very well: lemon. You'll go far. I wish you would start now."],
        "honey": ["Honey. I would rather not say what it costs me.", "Very well, they take honey in their tea. Are you always like this?"]},
    "seat": {
        "fire": ["By the fire, then. It is a small room; I lost track.", "Very well: by the fire. Do leave the furniture as you found it."],
        "window": ["By the window. I must have miscounted the chairs.", "Very well, my guest sat by the window. You do take an interest in seating."],
        "ladder": ["On the ladder. I was embarrassed to say.", "Very well: on the ladder. I do own chairs, for what it's worth."]},
}
AGAIN = ["As I said: {word}.", "I have told you that. {Word}.", "{Word}. It hasn't changed since you last asked."]
AGAIN_RIGHT = ["We have been through that. {Word}.", "I've put that right once already: {word}."]

DARE = ["A strong word. Show me.", "Am I? Then show me what says so.", "By all means. Show me.", "Is that so? There is a whole room down there. Show me."]
NO_PROOF = ["And what is that supposed to tell us?", "That has never contradicted me in its life.", "You will have to do better than that. The sea won't wait for you to try.",
            "I have lived with that for thirty years. It has never said a word against me."]
BYE = ["No. But they will be touched that you thought of them.", "Not tonight, no. Do mind the bottom step: it's under water.", "The tide has taken its due. I trust you'll find the next one kinder."]
NAME = ["Anything but the name. It's on the plate.", "That would be the name, or near enough. No.", "You have nine cards down there and one slot up here. I shan't do it for you."]
WHICH = ["Which of my answers would that be? I have given several.", "I should like to know which one, if I'm to be insulted properly."]
NOTHING_YET = ["I haven't told you anything yet. Do give me a chance.", "A liar, already? You haven't asked me anything."]
UNSURE = ["The pipe swallowed half of that. Were you asking {about}?", "I'm not certain I follow. Do you want to know {about}?", "You sound a good deal like the wind. Were you asking {about}?"]
ABOUT = {"hour": "when my guest came", "coat": "about my guest's coat", "tea": "what they take in their tea", "seat": "where they sat"}
SMALL = ["I'm sure that is very interesting where you come from.", "There are things I answer, and that isn't one of them.", "I have somebody to see to up here. Was there anything else?",
         "The pipe does that. It swallowed the middle of your sentence.", "Do go on. I shall be putting the cups away.", "I have often thought so too, and it has never helped."]

ASIDES = {
    "coats": ["Hands off the coats, if you please. You are not cold yet."],
    "basin": ["Mind the basin. I have only the one."],
    "clock": ["It keeps good time. It has nothing else to do out here."],
    "almanac": ["One page a day. I would thank you not to read ahead."],
    "jug": ["That was my mother's. Do put it back exactly as it was."],
    "sill": ["Those are for guests. You weren't asked."],
    "window": ["Finger marks. I can hear them from here."],
    "chair": ["That chair has a leg of its own now. I made it myself."],
    "seat": ["Do sit, by all means. People who sit down always stay too long."],
    "cards": ["That dish is not for touching. It is for receiving."],
    "stove": ["I can't help it if you burn yourself, but try not to leave a mark."],
    "cat": ["I shouldn't. She bites, and then she's sorry, and then she bites."],
    "door": ["Kindly don't lean on it. It has been oiled."],
    "ladder": ["That goes up. You don't."],
    "gauge": ["Do keep an eye on that. I do."],
    "plate": ["I polish it on Fridays. You may read it any day."],
    "pipe": ["There is no need to breathe into it."],
    "lamp": ["It is a lamp. I had supposed you would have seen one."],
}
# On some nights a thing calls for a remark of its own, and then no model is asked for one.
TONIGHT = {
    1: {"sill": "Do not light those. They were a gift.", "chair": "Leave the pail where it is, if you'd be so kind.", "basin": "Mind the basin. It is fuller than it looks."},
    2: {"seat": "I had meant to see to that window.", "window": "Don't lean on the glass. I should like to keep the rest of it.", "jug": "That was my mother's. I hope it hasn't cracked.",
        "sill": "Nobody has any use for ice until they have to carry it.", "basin": "That was a perfectly good basin yesterday."},
    3: {"ladder": "Cups have a shelf. I have pointed it out.", "cat": "She isn't allowed wool. She knows she isn't.", "cards": "Leave the egg. I may not have finished.", "sill": "That jar is for an occasion. You aren't one."},
}
GREET = {
    1: ["Good afternoon. I don't remember inviting anybody, but do come in out of that. The water will see you out."],
    2: ["You again. Do shut the door. One of my windows is open already, as you'll see."],
    3: ["It isn't six yet. Nobody calls before six."],
}
GREET_AGAIN = ["You again. The sea hasn't got any slower, you know.", "Back so soon? I had only just put the cups away.", "Wipe your feet. You know where everything is by now."]


# ── what a model's line has to pass ────────────────────────────────────────────────────────────────────────────────

VALUES = {s: list(SIGNS[s]["values"]) for s in SIGNS}
# Words that could be taken for an answer: a line that isn't one must have none of them, an answer only its own.
FACTS = [v for s in VALUES for v in VALUES[s]] + [
    "one o'clock", "two o'clock", "three", "seven", "eight", "nine", "ten", "eleven", "twelve", "noon", "midday", "midnight", "morning", "afternoon", "dusk", "sunset", "sunrise",
    "green", "orange", "purple", "violet", "pink", "white", "black", "grey", "gray", "brown", "gold", "golden", "cream", "lemons", "hearth", "stove", "windows", "sill"]
LIGHTS = ["moon", "moonlight", "star", "stars", "starlight", "comet", "rainbow", "lightning", "northern lights", "dawn", "daybreak", "wisp", "sun", "sunlight", "sunshine"]
_HE = re.compile(r"\b(he|she|him|her|his|hers|himself|herself)\b", re.I)
_THEM = re.compile(r"\b(sir|madam|ma'am|miss|lad|laddie|boy|girl|gentleman|gentlemen|lady|ladies|man|men|woman|women|fellow|chap|child|dear|darling|love|my friend|young (?:man|lady|one|woman|person))\b", re.I)
_CALLS_YOU_GUEST = re.compile(r",\s*my guest\s*[,.!?…]|,\s*my guest$|^my guest,", re.I)
_ON_TRUTH = re.compile(r"\b(lie|lies|lied|lying|liar|true|truth|truthful\w*|honest\w*)\b", re.I)
_NOT = re.compile(r"\b(not|never|no|nor|neither|hardly|nobody|\w+n't)\b", re.I)
_ACTS = re.compile(r"[*(\[<{]")
_HABIT = re.compile(r"\bsince the (?:last )?tide\b|\bminds? of (?:its|their) own\b|\bis a colour\b", re.I)            # what a small model says about everything
_RUNS_ON = re.compile(r"\b(the|that|those|this|my) (\w+) ((?:it|they)(?:'s|'re| is| are| has| have| does| do)\b)", re.I)
_OUR = re.compile(r"\b(col|fav|hon|hum|neighb|parl|rum|harb|lab)or(?=(?:s|ed|ing|ite|ites|able|ful|less|hood)?\b)", re.I)
_RUDE = re.compile(r"\b(fools?|idiots?|stupid|damn\w*|shut up|blast|hell|bloody|dolt|oaf)\b", re.I)          # he is scrupulously polite
_OUTSIDE = re.compile(r"\b(ai|artificial intelligence|language models?|chatbots?|assistants?|json|prompts?|instructions?|key ?words?|keyboards?|computers?|internet|online)\b", re.I)      # none of that has reached the sand
_YES_NO = re.compile(r"^\W*(yes|no|yeah|nope|indeed|certainly|of course|correct|quite right|right)\b", re.I)
_TAGS = re.compile(r",('?)\s*(?:you know|you see|you understand|I assure you|I must (?:say|admit|confess)|you)(?=\s*(?:[.!?…]|$))", re.I)      # some models end every sentence with one
_PICTURES = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
_NAMES = re.compile(r"\b(" + "|".join(g["name"] for g in GUESTS.values() if g["name"] != "Will") + r")\b", re.I)
_WILL = re.compile(r"(?<=[a-z,;:] )Will\b(?! (?:you|that|it|they|there|this|I|we|not)\b)")


def has(word: str, line: str) -> bool:
    return re.search(r"\b" + re.escape(word) + r"\b", line, re.I) is not None


def tidy(text) -> str:
    """A line as he would say it: one line, straight apostrophes, no quotation marks, a full stop at the end."""
    line = " ".join(str(text or "").replace("’", "'").replace("‘", "'").replace("—", ", ").replace("–", ", ").split())
    line = re.sub(r"[\"“”]", "", _PICTURES.sub("", line)).replace(" ,", ",").strip(" -")
    line = _TAGS.sub(r"\1", line)
    line = re.sub(r"\bi\b(?=[ '])", "I", _OUR.sub(r"\1our", line).replace("gray", "grey"))
    line = re.sub(r"\b(it|thing|one|clock|cat|stove|lamp|ladder|door) don't (?=(?:like|want|need|mind|care|appreciate|enjoy)\b)", r"\1 doesn't ", line)
    line = re.sub(r"\b([Aa]) (?=[aei]\w|o(?!ne)\w|hour|honou)", r"\1n ", line)
    if not re.match(r"(?:if|when|once|unless|whenever|whatever)\b", line, re.I):          # "mind the cat it bites"
        line = _RUNS_ON.sub(lambda m: f"{m[1]} {m[2]}. {m[3][0].upper()}{m[3][1:]}", line)
    return "" if not line else line[0].upper() + line[1:] + ("" if line[-1] in ".!?…" else ".")


def faults(line: str, must: str = "", may=(), never=(), most: int = 26, said=()) -> list:
    """What is wrong with a line, in words. must: the word it has to have, and mean. may: words of the facts it is allowed besides."""
    if not line:
        return ["empty"]
    out = []
    if must:
        if not has(must, line):
            out.append("without " + must)
        first = re.split(r"(?<=[.!?…])\s+", line)[0]
        if has(must, first) and _NOT.search(first):
            out.append("denies it")                         # "their coat isn't blue" has the word in it and says the opposite
    out += ["says " + w for w in [*FACTS, *LIGHTS, *never] if w != must and w not in may and has(w, line)]
    if re.search(r"\d", line):
        out.append("has a figure in it")
    if _HE.search(line):
        out.append("he or she")
    if _NAMES.search(line) or _WILL.search(line):
        out.append("names somebody")
    if _THEM.search(line):
        out.append("guesses who is there")
    if _CALLS_YOU_GUEST.search(line):
        out.append("calls the visitor a guest")
    if _ACTS.search(line):
        out.append("stage direction")
    if _RUDE.search(line):
        out.append("rude")
    if _OUTSIDE.search(line):
        out.append("steps out of the story")
    if len(line.split()) > most:
        out.append("too long")
    if plain(line) in {plain(s) for s in said}:
        out.append("said before")
    return out


def answer_faults(first: str, more: str, sign: str, value: str, was: str = "", said=()) -> list:
    """For an answer with a remark after it. was: what he said before he was caught."""
    out = faults((first + " " + more).strip(), value, may=[was] if was else [], said=said)
    if not more:
        out.append("no remark")
    if not was and _ON_TRUTH.search(first + " " + more):
        out.append("talks about truth")
    if was and has(was, first):
        out.append("says it again")
    if sign == "seat" and not re.search(rf"\b(?:by|on|up|at|to|of|near|beside|before) (?:the|my) (?:\w+ )?{value}\b", first, re.I):
        out.append("names no seat")                         # "they sat ladder"
    if more and any(plain(s).endswith(plain(more)) for s in said):
        out.append("said before")
    return out


def talk_faults(line: str, never=(), said=(), may=()) -> list:
    """For a remark or small talk: it must not sound like an answer to anything. may: words it can have although they are used in answers."""
    out = faults(line, may=may, never=[*never, "guest", "guests"], most=24, said=said)
    if _YES_NO.search(line):
        out.append("says yes or no")
    if _ON_TRUTH.search(line):
        out.append("talks about truth")
    return out


def worn(line: str, made) -> bool:
    """Whether a line is one of the formulas a small model falls into, or has five words in a row that one of the last lines had too."""
    def rows(text):
        words = plain(text).split()
        return {tuple(words[i:i + 5]) for i in range(len(words) - 4)}
    mine = rows(line)
    return bool(_HABIT.search(line)) or any(mine & rows(m) for m in made)


# Words anybody uses all the time. All the others with five letters or more tell something, and are heard when they come again and again.
_COMMON = frozenset("""about after again against almanac almost alone always among another anybody anyone anything around away because before being better between calendar cards careful chair chairs clock coats
    could couldn doesn doing down drawer each either enough even evening every everybody everything exactly expect find first gauge gone good guest guests have haven here honey house however
    itself just keep kettle kindly know ladder ladders least leave lemon less like little long look looking make making many matter might more most much must myself need never nobody nothing
    often once only other others ought over people perhaps plate plates please quite rather really right room said same shall should shouldn since some somebody someone something soon still
    stove such suppose sure table take takes tell than that their them then there these they thing things think this those though through time today tonight touch touched touches touching truth
    try trying under until upon very visitor want water well were weren what whatever when where whether which while will window windows with without would wouldn yellow your yours yourself""".split())


def telling(text: str) -> set:
    return {re.sub(r"(?:s|ly|ing|ed)$", "", w) for w in re.findall(r"[a-z]{5,}", re.sub(r"'[a-z]+", "", text.lower())) if w not in _COMMON}


def harps_on(line: str, made, most: int = 2) -> str:
    """A telling word of this line that as many of the last lines had too. To some models everything in the house is dusty. "" when there is none."""
    before = [telling(m) for m in made]
    return next((w for w in sorted(telling(line)) if sum(w in b for b in before) >= most), "")


def plain(text: str) -> str:
    return re.sub(r"[^a-z ]", "", str(text).lower()).strip()


def pick(lines: list, used=()) -> str:
    """The first of these that hasn't been said yet, or the one that was said longest ago."""
    fresh = [line for line in lines if line not in used]
    return fresh[0] if fresh else min(lines, key=lambda line: max(i for i, u in enumerate(used) if u == line))
