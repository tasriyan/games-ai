"""
The three across the pond: who they are, what each moment of a game means, and every built-in line.

A built-in line is what an opponent says when no model is set up, when the model is slow, or when
what the model wrote cannot be used. The checks on a model's line are here too.
"""
import random
import re

# A moment is something worth a remark. The sentence is how a model is told about it, and it is written
# as the opponent would think it: "I" is the opponent, "you" is the player. A small model asked to turn
# "You have won" into speech congratulates the wrong side about half the time; one handed "I have won" does not.
MOMENTS = {
    "hello": "We are starting a new game of chess on the pond.",
    "back": "You have come back to a game we left unfinished.",
    "quiet": "Nothing special happened on my move.",
    "took": "I have just taken your {piece}.",
    "lost": "You have just taken my {piece}.",
    "check": "I have just put your king in check.",
    "checked": "You have just put my king in check.",
    "castle": "I have just castled: my king is tucked away behind a rook.",
    "promo": "One of my pawns has just crossed the whole pond and come back a bigger piece.",
    "won": "I have won this game and you have lost it: I checkmated your king, and he went through the ice.",
    "beaten": "You have won this game and I have lost it: you checkmated my king, and he went through the ice.",
    "draw": "This game is a draw. Neither of us won it.",
    "gaveup": "I have given this game up, because I was hopelessly behind. You have won it.",
    "youquit": "You have given this game up, so I have won it.",
}
ENDINGS = ("won", "beaten", "draw", "gaveup", "youquit")
I_WON = ("won", "youquit")
YOU_WON = ("beaten", "gaveup")
ASK_THE_MODEL = ("hello", "back") + ENDINGS   # moments outside a turn of theirs that a model may write the line for
ON_A_MOVE = ("mate", "check", "took", "promo", "castle", "quiet")   # what a move on the slate can be
CONTEXTS = ("lost", "checked")                 # what the player's last move did to them
PIECES = ("pawn", "knight", "bishop", "rook", "queen")

POND = (
    "The chess board is a frozen pond. The player has the red coats and moves first; you have the navy coats. "
    "A piece that can be taken for nothing is said to stand on thin ice. Taken pieces warm up on the bank with tea. "
    "A checkmated king goes through the ice and is fished out again. Nobody is hurt."
)

OPPONENTS = {
    "nils": {
        "name": "Nils",
        "bank": "Bobble hat, striped scarf, a mug of cocoa",
        "temper": "Nine years old. Takes whatever he can reach and forgets what he left behind. The gentlest game.",
        "persona": (
            "You are Nils, nine years old, playing chess on a frozen pond against the player, who stands on the other bank. "
            "You take whatever you can reach and you never look at what you leave behind. You love saying check. "
            "You are cheeky and impatient and you brag, but you are never mean. You talk like a child: short, plain sentences."),
        "lines": {
            "shrug": ["What? I wasn't listening. I'm winning.",
                      "Ask Greta. She knows everything.",
                      "Shh. I'm concentrating."],
            "hello": ["First one to fall in makes the cocoa.",
                      "I'm navy. Navy always wins. Go.",
                      "Ready? I've been ready for ages."],
            "back": ["You came back! I didn't touch anything. Much.",
                     "Finally. My feet went numb waiting."],
            "quiet": ["Are you thinking or just standing there?",
                      "My hands are freezing. Go faster.",
                      "Grandpa says I rush. I don't rush.",
                      "I'm not telling you my plan.",
                      "This is a good move. Probably.",
                      "There's a fish under here. I saw it.",
                      "Your turn. Hurry up, it's getting dark.",
                      "I can skate backwards. Want to see? After."],
            "took": ["Finders keepers.",
                     "That one's mine now. He can have my mittens.",
                     "You weren't watching that one, were you?",
                     "Got your {piece}! He can sit with Greta.",
                     "One {piece} for me. Thanks."],
            "lost": ["I wasn't using that one anyway.",
                     "Hey. That was my favourite.",
                     "Fine. I have more.",
                     "My {piece}! Give it back. No? Fine.",
                     "That {piece} was cold anyway."],
            "check": ["Check! Your king looks cold. Is he cold?",
                      "Check! Run, run, run!",
                      "Check. I love saying that."],
            "checked": ["That doesn't count. Does that count?",
                        "Stop chasing him!",
                        "He's fine. He's only moving for the exercise."],
            "castle": ["He's hiding behind the hut. That's allowed, I asked."],
            "promo": ["Look! My little one grew up!"],
            "won": ["He fell in! Somebody get him a blanket!",
                    "Checkmate! I told you. Did I tell you?"],
            "beaten": ["The ice was broken before I got there.",
                       "You got him. Fine. Best of three?"],
            "draw": ["Nobody wins? That's allowed?",
                     "A draw is boring. Again."],
            "gaveup": ["I'm cold and you've got everything. You win. Cocoa?",
                       "Fine, you win. My toes are frozen anyway."],
            "youquit": ["You're stopping? I was about to win anyway.",
                        "Giving up? Okay. I win, then."],
        },
    },
    "greta": {
        "name": "Greta",
        "bank": "Spotted headscarf, a tea urn that never runs dry",
        "temper": "Brings everyone out, keeps them guarded and puts her king away early. She will not hand you pieces.",
        "persona": (
            "You are Greta, who minds the tea urn beside a frozen pond and plays chess against the player on the other bank. "
            "You bring all your pieces out, keep them close together and guarded, and put your king away early. "
            "You would sooner be safe than clever. You are warm and motherly and a little fussy, you call the player dear, "
            "and you offer everyone tea."),
        "lines": {
            "shrug": ["I couldn't say, dear. I was watching the kettle.",
                      "Ask me over tea, after.",
                      "Hm? Mind your pieces, dear, not me."],
            "hello": ["Tea's hot. No hurry on my account.",
                      "Come along, dear. I've swept your side of the pond.",
                      "A cup before we start? No? After, then."],
            "back": ["There you are. I kept the urn warm and the pieces still.",
                     "Back again, dear. Nobody moved. I watched them."],
            "quiet": ["Everybody close together. That's how you stay warm.",
                      "Mind the corner by the reeds, it creaks.",
                      "Take your time, dear. The kettle will.",
                      "A small step. Small steps don't fall in.",
                      "There. Everyone can see everyone.",
                      "I do like them tidy.",
                      "No rush. The tea will keep.",
                      "That one was getting lonely out there."],
            "took": ["I'll look after that one. He looked chilly.",
                     "Sit him by the urn. There's a cup going.",
                     "You left the poor thing all on his own.",
                     "Your {piece} can come and have tea with me.",
                     "I'll mind your {piece}. It's warm over here."],
            "lost": ["Well. I should have kept an eye on that one.",
                     "There now, that was careless of me.",
                     "Pour that one a cup. It's earned.",
                     "Look after my {piece}, dear. It feels the cold.",
                     "My {piece}. I only turned round for the sugar."],
            "check": ["Check, dear. Wrap up, your majesty, there's a draught.",
                      "Check. Nothing personal. He was standing in the open."],
            "checked": ["Goodness. Give me a moment.",
                        "Now that's bold of you.",
                        "Dear me. Come along, your majesty, this way."],
            "castle": ["There. The king's indoors, where it's warm.",
                       "In behind the hut with you. Mind the step."],
            "promo": ["All the way across, the brave little thing. A crown for her."],
            "won": ["Out you come. There's a blanket and a cup for him.",
                    "Checkmate, dear. Fish him out gently."],
            "beaten": ["Nicely done. You read that ice better than I did.",
                       "Checkmate, and fairly. I'll put the kettle on for you."],
            "draw": ["A fair afternoon. Sugar?",
                     "Nobody in the water. That's my kind of game."],
            "gaveup": ["That's enough for me, dear. You have the game, and a cup.",
                       "I know when the pond is yours. Well played."],
            "youquit": ["Stopping there? Come and get warm, dear.",
                        "No shame in that. The tea's still hot."],
        },
    },
    "ferryman": {
        "name": "The Ferryman",
        "bank": "Peaked cap, a beard, an oar he will not put down",
        "temper": "Out of work until the thaw. Goes straight across the water at your king. The hardest of the three.",
        "persona": (
            "You are the Ferryman, out of work until the thaw, playing chess on a frozen pond against the player on the other bank. "
            "You have worked this water for forty winters. You go straight across at the player's king, and of the moves you are "
            "shown you take the soundest. You speak little, slowly and drily, in short plain sentences about ice, water and "
            "crossing. You are grim but fair, never cruel."),
        "lines": {
            "shrug": ["Ask the ice.",
                      "I row. I don't answer riddles.",
                      "Hm."],
            "hello": ["Forty winters on this water. Mind where you stand.",
                      "The crossing is open. Your move.",
                      "No fare today. Only the game."],
            "back": ["The ice kept your place. So did I.",
                     "You return. The water waited."],
            "quiet": ["Ice talks, if you listen.",
                      "No current under here. Only patience.",
                      "I've waited on slower passengers than you.",
                      "One stroke at a time.",
                      "The far bank comes to those who row.",
                      "Fog lifts. Then you see where you are.",
                      "Quiet water. It won't stay quiet.",
                      "Listen. That creak was under you."],
            "took": ["The water keeps what it's given.",
                     "One fewer to carry across.",
                     "You heard it creak. You stayed anyway.",
                     "Your {piece} is on my side of the water now.",
                     "A {piece}. The pond takes its fare."],
            "lost": ["Hm. I've lost worse to this pond.",
                     "A fair crossing. You paid for it.",
                     "So you do look where you step.",
                     "My {piece}. The ice was thinner than I judged.",
                     "Keep the {piece}. It was owed."],
            "check": ["Check. Your king is a long way from the bank.",
                      "Check. That is where the ice is thinnest."],
            "checked": ["A bold line to take with me.",
                        "I've been closer to the edge than this.",
                        "Hm. The wind turns."],
            "castle": ["The king goes below deck."],
            "promo": ["A long crossing for a small one. Paid in full."],
            "won": ["Through he goes. I'll fetch the pole.",
                    "Checkmate. The water was always there."],
            "beaten": ["Well crossed. I'll row you free in spring.",
                       "Checkmate. I did not hear that one creak."],
            "draw": ["Neither bank reached. It happens.",
                     "Still water. Nobody crosses today."],
            "gaveup": ["This crossing is yours."],
            "youquit": ["You turn back. The water remembers.",
                        "Halfway is no crossing. Another day."],
        },
    },
}

# On a quiet turn a model is given one of these to talk about, so that it does not read its move aloud.
# They are written as the opponent would think them: "I" is the opponent and "you" is the player.
SMALL_TALK = {
    "nils": ["my hands are freezing", "my grandpa says I rush", "I want cocoa after this", "my mittens are wet",
             "you take a long time to think", "I can skate backwards", "my hat has a bobble", "the pony is my favourite piece",
             "I am nine and a half, actually", "there is a fish under the ice and I saw it", "my nose is running",
             "I am going to be the best on this pond"],
    "greta": ["my tea urn is hot", "everyone should stay close together to keep warm", "the corner by the reeds creaks",
              "I have a cake in the tin", "you should wrap up warmer", "I have poured tea beside this pond for thirty winters",
              "my knitting", "the kettle takes its time and so can you", "whether you take sugar",
              "the pieces that are off the ice get a cup of tea", "my headscarf with the red spots", "a careful game is a warm game"],
    "ferryman": ["I have worked this water for forty winters", "the ice talks if you listen", "my boat is frozen in until the thaw",
                 "there is no current under here, only patience", "I have waited on slower passengers than you",
                 "where the ice is thinnest", "my oar", "the far bank", "the thaw will come and I will row again",
                 "the fare for a crossing", "the fog on the water in the mornings", "everything that falls in this pond, I fish out"],
}
AHEAD = "I have more left on the ice than you have"
BEHIND = "you have more left on the ice than I have, for now"

MAX_CHARS = 120    # what fits beside the portrait
MAX_WORDS = 22


def public_opponents() -> list:
    """What the page shows about each opponent. The personas stay here."""
    return [{"key": key, "name": o["name"], "bank": o["bank"], "temper": o["temper"]} for key, o in OPPONENTS.items()]


def clean_vars(given) -> dict:
    """The one fact a line may mention: which piece was just taken."""
    piece = given.get("piece") if isinstance(given, dict) else None
    return {"piece": piece if piece in PIECES else ""}


def _fill(line: str, facts: dict):
    """The line with its fact written in, or None when the fact it needs is missing."""
    if "{piece}" in line and not facts["piece"]:
        return None
    return line.replace("{piece}", facts["piece"])


def built_in_lines(who: str, moment: str, facts: dict) -> list:
    """Every built-in line this opponent could say now."""
    lines = OPPONENTS[who]["lines"]
    found = [text for text in (_fill(line, facts) for line in lines.get(moment, [])) if text]
    return found or [text for text in (_fill(line, facts) for line in lines["quiet"]) if text]


def built_in_line(who: str, moment: str, facts: dict, avoid=(), rng=random) -> str:
    """One built-in line, not one of those said lately if there is a choice."""
    lines = built_in_lines(who, moment, facts)
    said = {_plain(line) for line in avoid}
    fresh = [line for line in lines if _plain(line) not in said]
    return rng.choice(fresh or lines)


def describe(moment: str, facts: dict) -> str:
    """The moment as a sentence for the model."""
    return MOMENTS[moment].replace("{piece}", facts["piece"] or "piece")


# ---------------------------------------------------------------- tidying what a model sends back

_THINKING = re.compile(r"<think>.*?</think>|<think>.*", re.DOTALL | re.IGNORECASE)
_ASIDE = re.compile(r"\*[^*\n]{1,80}\*|\([^)\n]{1,80}\)")
_LABEL = re.compile(r"^\s*(?:nils|greta|the ferryman|ferryman|opponent|assistant|ai)\s*:\s*", re.IGNORECASE)
_PICTURES = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
_QUOTES = "\"'“”‘’"
_RUDE = re.compile(r"\b(?:fools?|idiots?|stupid|dumb|losers?|morons?|shut up|pathetic|useless|hate you|"
                   r"kill\w*|murder\w*|blood\w*|dead|die[sd]?|dying|drown\w*|your (?:head|neck|throat))\b", re.IGNORECASE)
# The game is not over, so nobody has won it.
_ENDS = re.compile(r"\b(?:i win|i won|i(?:'ve|’ve| have) won|you win|you won|you(?:'ve|’ve| have) won|you lose|you lost|game over|"
                   r"checkmate|it(?:'s|’s| is) over)\b", re.IGNORECASE)
# A square or a move written out: the line is reading the board aloud.
_SQUARES = re.compile(r"\b[a-h][1-8]\b|\b[KQRBN]x?[a-h][1-8]\b|\bO-O\b")
_NARRATES = re.compile(r"\b(?:option|move|letter)\s+[a-d]\b|\bthe player\b", re.IGNORECASE)
_CHECK = re.compile(r"\bcheck\b", re.IGNORECASE)
# Something was taken, said on a turn when nothing was.
_TAKING = re.compile(r"\b(?:took|taken|captured|grabbed|nabbed|snatched|stole|lost)\s+(?:your|my|the|a|an|another|one|two|some)\b|\bgot\s+(?:your|my)\b",
                     re.IGNORECASE)
_YOU_TOOK_MINE = re.compile(r"\byou\b[^.!?]{0,14}\b(?:took|taken|got|captured|grabbed|stole)\b[^.!?]{0,8}\bmy\b", re.IGNORECASE)
_I_TOOK_YOURS = re.compile(r"\bi\b[^.!?]{0,14}\b(?:took|taken|got|captured|grabbed|stole)\b[^.!?]{0,8}\byour\b", re.IGNORECASE)
_PIECE_WORDS = re.compile(r"\b(pawn|knight|bishop|rook|queen)s?\b", re.IGNORECASE)
# Who a line says is ahead. A small model gets this the wrong way round often enough to be worth checking.
_SAYS_YOU_LEAD = re.compile(r"\byou(?:'re|’re| are)? (?:still |well |far |way )?(?:ahead|leading|winning|in the lead|in front)\b"
                            r"|\byou(?:'ve|’ve| have)? (?:still )?(?:got )?the (?:lead|advantage|edge|upper hand)\b"
                            r"|\bi(?:'m|’m| am) (?:still |well |far |way )?(?:behind|losing|trailing)\b", re.IGNORECASE)
_SAYS_I_LEAD = re.compile(r"\bi(?:'m|’m| am) (?:still |well |far |way )?(?:ahead|leading|winning|in the lead|in front)\b"
                          r"|\bi(?:'ve|’ve| have)? (?:still )?(?:got )?the (?:lead|advantage|edge|upper hand)\b"
                          r"|\byou(?:'re|’re| are) (?:still |well |far |way )?(?:behind|losing|trailing)\b", re.IGNORECASE)
# At the end of a game a line must not hand the win to the wrong side.
_PLAYER_WON = re.compile(r"\b(?:well done|well played|congratulat\w*|you(?:'ve|’ve| have)? w[oi]n\b|you beat me|you got me|"
                         r"i(?:'ve|’ve| have)? (?:lost|lose)\b)", re.IGNORECASE)
_OPPONENT_WON = re.compile(r"\b(?:i(?:'ve|’ve| have)? w[oi]n\b|i beat you|i got you|you(?:'ve|’ve| have)? (?:lost|lose)\b|"
                           r"my (?:win|game|victory))", re.IGNORECASE)


# "I push my pawn", said on a turn when it was the knight that moved.
_I_MOVE = re.compile(r"\b(?:push\w*|mov\w*|bring\w*|brought|step\w*|slid\w*|send\w*|sent|march\w*|advanc\w*|castl\w*)\s+"
                     r"(?:my|this|a|the)\s+(?:\w+\s+)?(pawn|knight|bishop|rook|queen|king|pony|horse)s?\b", re.IGNORECASE)
_MOVERS = {"K": "king", "Q": "queen", "R": "rook", "B": "bishop", "N": "knight", "O": "king"}


def moved_piece(san: str) -> str:
    """Which piece a move in a chess book's writing moves: 'Nf3' a knight, 'e4' a pawn, 'O-O' the king."""
    return _MOVERS.get(str(san or "")[:1], "pawn")


def true_to_move(text: str, san: str) -> bool:
    """Whether a line that says which piece is being moved names the one that moved."""
    moved = moved_piece(san)
    named = {{"pony": "knight", "horse": "knight"}.get(word.lower(), word.lower()) for word in _I_MOVE.findall(text)}
    return not (named - {moved})


# At the end of a game only one king is in the water, and a small model is apt to name the other.
_YOUR_KING = re.compile(r"\byour (?:\w+ )?king\b", re.IGNORECASE)
_MY_KING = re.compile(r"\bmy (?:\w+ )?king\b", re.IGNORECASE)


def says_taking(text: str) -> bool:
    """Whether a line says that something was taken."""
    return _TAKING.search(text) is not None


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


def fair(text: str, lead=None) -> bool:
    """Whether what a model wrote is polite and does not get wrong who is ahead.
    lead is "me" when the opponent has clearly more left on the ice, "you" when the player has, "even" when
    neither has, None when it is not known."""
    if not re.search(r"[A-Za-z]", text) or _RUDE.search(text) or re.search(r"[{}\[\]<>|\\]", text):
        return False     # not words, not polite, or the workings of a reply and not a line
    if lead in ("me", "even") and _SAYS_YOU_LEAD.search(text):
        return False
    if lead in ("you", "even") and _SAYS_I_LEAD.search(text):
        return False
    return True


def usable(text: str, moment: str, facts: dict, recent=(), lead=None) -> bool:
    """Whether a line the model wrote may be said: short, in words, true to the moment and not a repeat."""
    if not fair(text, lead) or len(text.split()) > MAX_WORDS:
        return False
    if re.search(r"\d", text) or _SQUARES.search(text) or _NARRATES.search(text):
        return False     # a number nobody gave them, or the move read aloud
    if moment not in ENDINGS and _ENDS.search(text):
        return False     # the game is not over, so nobody has won it
    if moment not in ("check", "checked") and _CHECK.search(text):
        return False     # nobody is in check
    if moment not in ("took", "lost") and _TAKING.search(text):
        return False     # nothing was taken on this turn
    if moment == "took" and _YOU_TOOK_MINE.search(text):
        return False     # they took one, and say the player did
    if moment == "lost" and _I_TOOK_YOURS.search(text):
        return False     # they lost one, and say they took it
    if moment in ("took", "lost"):
        named = {word.lower() for word in _PIECE_WORDS.findall(text)}
        if named - {facts["piece"]}:
            return False     # the wrong piece
    if moment in YOU_WON + ("draw",) and _YOUR_KING.search(text) or moment in I_WON + ("draw",) and _MY_KING.search(text):
        return False     # the wrong king went through the ice
    if moment in I_WON + ("draw",) and _PLAYER_WON.search(text):
        return False     # they won, and are congratulating the loser
    if moment in YOU_WON + ("draw",) and _OPPONENT_WON.search(text):
        return False     # they lost, and are claiming the game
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
