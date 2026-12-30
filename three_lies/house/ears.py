"""
What the visitor types, sorted by what it is about.

A typed question costs a step of tide, just like a pressed button, so it must never be taken for something it isn't. The words are
sorted here by plain rules, and the model sorts them too: only when both say the same is the question asked. See visit.py.
"""
import re

from three_lies.house.nights import GUESTS

_N = r"(?:four|five|six|[1-9]|1[0-2]|ten|noon)"
WORDS = {
    "hour": re.compile(r"\bwhen\b(?!.*\b(?:sat|sit|sitting)\b)|\bwhat time\b|\b(?:what|which|at what) hour\b|\bo'?\s?clock\b|\bhow (?:long|late|early|soon)\b|\barriv\w*|\b(?:time|hour) (?:of|did|was|they|your)\b"
                       r"|\b(?:late|early)\b.*\b(?:came|come|knock\w*|here)\b|\b(?:come|came|here|turn(?:ed)? up|knock\w*|arrive\w*|get here|got here)\b.*\b(?:at|by|before|after|since|around|until)\b (?:about )?" + _N + r"\b|\bsince " + _N + r"\b"
                       r"|\bbefore\b.*\b(?:dark|sunset|the sun|tide|lunch|supper|breakfast)\b", re.I),
    "coat": re.compile(r"\bcoats?\b|\bcolou?rs?\b|\bwear(?:s|ing)?\b|\bwore\b|\bworn\b|\bjackets?\b|\bcloaks?\b|\boilskins?\b|\bhooks?\b|\b(?:blue|yellow|red) one\b|\bdressed\b", re.I),
    "tea": re.compile(r"\btea\b|\bmilk\b|\blemons?\b|\bhoney\b|\bcups?\b|\bsugar\b|\bdrink(?:s|ing)?\b|\bdrank\b|\bsaucers?\b", re.I),
    "seat": re.compile(r"\bsit(?:s|ting)?\b|\bsat\b|\bseats?\b|\bseated\b|\bchairs?\b|\barmchair\b|\bon (?:the|that|your) ladder\b|\bstool\b|\bby the (?:fire|window|stove|glass)\b|\bwhere in (?:the|this|your) room\b", re.I),
}
_LIGHTS = r"moon|evening star|comet|rainbow|lightning|thunderbolt|northern lights?|aurora borealis|the dawn|st\.? elmo\w*|will[- ]o\S*[- ]\S*wisp|wisp"
NAMES = re.compile(r"\b(?:" + "|".join(g["name"] for g in GUESTS.values() if g["name"] not in ("Will", "Dawn")) + "|" + _LIGHTS + r")\b"
                   r"|\bwho(?:'s|s)?\b(?!.*\b(?:sat|sit|milk|lemon|honey|coat|chair|cup)\b)|\bwhat(?:'s| is| was) (?:their|your guest'?s?|the guest'?s?|the|his|her) name\b|\bname of\b|\btheir name\b|\bcalled\b", re.I)
_WILL = re.compile(r"\b(?:is it|was it|it's|its|called|named|with|about) (?:Will|will|Dawn|dawn)\b(?! (?:come|be|it|you|the))")
LIAR = re.compile(r"\b(?:li(?:e|es|ed|ar|ars)|lying)\b(?! down)|\b(?:untrue|not true|isn'?t true|wasn'?t true|don'?t believe|do not believe|nonsense|rubbish|false|fib\w*)\b", re.I)
_SOMEBODY_ELSE = re.compile(r"\byour (?:own |best |good )?(?:coat|tea|milk|lemons?|honey|cup|chair|seat|oilskin)s?\b|\b(?:do|did|will|would|can|could) you (?:\w+ )?(?:take|drink|wear|sit|like|have|want|own)\b|\bare you\b|\byours\b"
                            r"|\b(?:may|might|can|could|shall|should) (?:I|we)\b|\b(?:I|we)(?:'d| would)? (?:like|love|want|need|fancy)\b|\bmy (?:own )?(?:coat|tea|milk|lemons?|honey|cup|chair|seat)s?\b|^\W*(?:and |so |but |well |then )*who\b"
                            r"|\bwhat time is it\b|\bwhat(?:'s| is) the time\b", re.I)
LETTERS = {"A": "hour", "B": "coat", "C": "tea", "D": "seat", "E": ""}


def clean(text, most: int = 160) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())[:most]


def asks_the_name(text: str) -> bool:
    return bool(NAMES.search(text) or _WILL.search(text))


def calls_him_a_liar(text: str) -> bool:
    return bool(LIAR.search(text))


def about_somebody_else(text: str) -> bool:
    """Whether this could be about the keeper's own coat or tea, the visitor's, or the time of day. Then it is worth asking back before it costs anything."""
    return bool(_SOMEBODY_ELSE.search(text)) and not re.search(r"\b(?:guests?|they|them|their|theirs)\b", text, re.I)


def signs(text: str) -> list:
    """Which of the four things these words could be about. The one that the question itself asks for comes first."""
    found = [s for s, r in WORDS.items() if r.search(text)]
    lead = {"hour": r"^\W*(?:and |so |but |well |then )*(?:when|what time|at what|how long)\b", "coat": r"\bwhat colou?r\b|\bwhich coat\b|\bwhose\b.*\bcoat\b", "seat": r"^\W*(?:and |so |but |well |then )*(?:where|which (?:chair|seat))\b", "tea": r"\bin (?:their|the|his|her|your guest'?s?) (?:tea|cup)\b"}
    return sorted(found, key=lambda s: 0 if re.search(lead[s], text, re.I) else 1)
