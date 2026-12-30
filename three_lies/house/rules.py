"""
The rules of a night.

Each of the four questions can be asked once and brings the sea up one step. The keeper has picked one other guest to point at and
answers as if it were that one, and because any two guests have exactly one thing in common, exactly three of his four answers are
lies. Whoever calls an answer a lie has to show the thing in the room that proves it. Then he must put that answer right, and it
costs nothing. A thing that proves nothing brings the sea up two steps. At eight the floor is wet, and he stops answering. The
round door takes one card.
"""
import random

from three_lies.house.nights import GUESTS, NIGHTS, SIGNS, places

TIDE = 8
QUESTION = 1
WRONG_PROOF = 2


class NotNow(ValueError):
    """Somebody has asked for something that the rules don't allow at this point."""


def speaks_against(piece: dict, value: str) -> bool:
    return value != piece["is"] if "is" in piece else value in piece["not"]


def in_common(a: str, b: str) -> list:
    return [s for s in SIGNS if GUESTS[a][s] == GUESTS[b][s]]


def provable(night: int, blame: str) -> list:
    """Which of the lies he will tell can be proved, if he points at this one."""
    return [s for s in SIGNS if any(p["sign"] == s and speaks_against(p, GUESTS[blame][s]) for p in NIGHTS[night]["evidence"])]


def left(seen: list, said: dict = None, right: dict = None) -> list:
    """Who it can still be, for somebody who has understood everything they saw and heard: at most one of his answers is true."""
    said, right = said or {}, right or {}
    out = []
    for g, facts in GUESTS.items():
        true = sum(facts[s] == v for s, v in said.items())
        if true > 1 or (len(said) == len(SIGNS) and true != 1) or any(facts[s] != v for s, v in right.items()):
            continue
        if not any(speaks_against(p, facts[p["sign"]]) for p in seen):
            out.append(g)
    return out


def fair(night: int, blame: str) -> bool:
    """Whether a visitor who looks at everything and proves what can be proved is certain in the end, if he points at this one."""
    guest, proofs = NIGHTS[night]["guest"], provable(night, blame)
    if blame == guest or blame in NIGHTS[night]["shown"] or len(proofs) < 2:
        return False
    return left(NIGHTS[night]["evidence"], {s: GUESTS[blame][s] for s in proofs}, {s: GUESTS[guest][s] for s in proofs}) == [guest]


def suspects(night: int, gone=()) -> list:
    """Everybody he could blame tonight. gone are the guests who have been let out already: nobody would believe him."""
    return [g for g in GUESTS if g not in gone and fair(night, g)]


def offer(night: int, gone=(), rng=random) -> list:
    """Three to choose from, each with how many of the lies could be proved. Among them, if there is one, somebody the room speaks against
    in everything, so that it matters which he takes."""
    pool = suspects(night, gone)
    worst = max(pool, key=lambda g: len(provable(night, g)))
    three = [worst, *rng.sample([g for g in pool if g != worst], 2)]
    rng.shuffle(three)
    return [(g, len(provable(night, g))) for g in three]


class Night:
    """One night as it is played. Everything in it can be written to a file and read back."""

    def __init__(self, number: int, blame: str):
        if number not in NIGHTS or blame not in GUESTS or blame == NIGHTS[number]["guest"]:
            raise ValueError("There is no such night.")
        self.number, self.blame = number, blame
        self.tide, self.failed = 0, 0
        self.said, self.right, self.vain = {}, {}, []       # what he has answered, what he had to put right, and where a wrong thing was shown to him
        self.card = ""                                      # the card that went into the door

    guest = property(lambda self: NIGHTS[self.number]["guest"])
    over = property(lambda self: bool(self.card))
    won = property(lambda self: self.card == self.guest)
    flooded = property(lambda self: self.tide >= TIDE)

    def story(self, sign: str) -> str:
        return GUESTS[self.blame][sign]

    def truth(self, sign: str) -> str:
        return GUESTS[self.guest][sign]

    def _open(self):
        if self.over:
            raise NotNow("The night is over.")
        if self.flooded:
            raise NotNow("The water is over the floor. He has stopped answering.")

    def ask(self, sign: str) -> str:
        self._open()
        if sign not in SIGNS:
            raise NotNow("That is not one of the four questions.")
        if sign in self.said:
            raise NotNow("You have asked him that.")
        self.said[sign] = self.story(sign)
        self.tide = min(TIDE, self.tide + QUESTION)
        return self.said[sign]

    def proof(self, sign: str, thing: str):
        """The piece of evidence that this thing is against his answer, or nothing."""
        return next((p for p in NIGHTS[self.number]["evidence"] if p["sign"] == sign and thing in p["where"] and speaks_against(p, self.said[sign])), None)

    def proofs(self, sign: str) -> list:
        """Every thing in the room that would prove what he says about sign to be a lie. For the keeper, who has to have an answer ready."""
        return [t for p in NIGHTS[self.number]["evidence"] if p["sign"] == sign and speaks_against(p, self.story(sign)) for t in p["where"]]

    def show(self, sign: str, thing: str):
        """His answer about sign is called a lie and he is shown a thing. Gives the evidence, or nothing if it proves nothing."""
        self._open()
        if sign not in self.said or sign in self.right:
            raise NotNow("There is nothing to prove there.")
        if thing not in places(self.number):
            raise NotNow("There is no such thing in the room.")
        found = self.proof(sign, thing)
        if found:
            self.right[sign] = self.truth(sign)
        else:
            self.failed += 1
            if sign not in self.vain:
                self.vain.append(sign)
            self.tide = min(TIDE, self.tide + WRONG_PROOF)
        return found

    def put_in(self, card: str) -> bool:
        if self.over:
            raise NotNow("The night is over.")
        if card not in GUESTS:
            raise NotNow("There is no such card.")
        self.card = card
        return self.won

    # ---- keeping it

    KEPT = ("number", "blame", "tide", "failed", "said", "right", "vain", "card")

    def pack(self) -> dict:
        return {k: getattr(self, k) for k in self.KEPT}

    @classmethod
    def unpack(cls, data: dict) -> "Night":
        """Raises ValueError when what is kept doesn't hold together."""
        try:
            n = cls(data["number"], data["blame"])
            said, right, vain = dict(data["said"]), dict(data["right"]), list(data["vain"])
            whole = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
            sound = (all(s in SIGNS and v == n.story(s) for s, v in said.items()) and all(s in said and v == n.truth(s) and v != said[s] for s, v in right.items())
                     and all(s in said for s in vain) and whole(data["failed"]) and data["tide"] == min(TIDE, len(said) * QUESTION + data["failed"] * WRONG_PROOF)
                     and (data["card"] == "" or data["card"] in GUESTS))
        except (KeyError, TypeError, AttributeError) as e:
            raise ValueError("That is not a night.") from e
        if not sound:
            raise ValueError("That is not a night.")
        n.said, n.right, n.vain, n.tide, n.failed, n.card = said, right, vain, data["tide"], data["failed"], data["card"]
        return n
