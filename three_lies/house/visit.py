"""
What goes on between the visitor and the house: every button on the page ends up here.

The page is shown what the visitor knows and nothing else. Who the guest is, and whom the keeper blames, stay in this process
until the card is in the door. at says where the visitor stands: title, outside, room, open (the right card), home, lost (the
wrong one) or shown (has asked who it was).
"""
import copy
import logging
import random
import threading

from three_lies.house import ears, lines
from three_lies.house.nights import GUESTS, LAST, NIGHTS, PLACES, SIGNS, places
from three_lies.house.rules import TIDE, Night, NotNow, WRONG_PROOF, offer, provable, speaks_against

logger = logging.getLogger(__name__)

COUNT = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight"]
TIMES = ["", "once", "twice", "three times"]
ENDS = {"open": True, "home": True, "lost": False, "shown": False}      # the last pages, and whether the evening was won to get there


def big(text: str) -> str:
    return text[:1].upper() + text[1:]


class Visit:
    def __init__(self, book, keeper, rng=random):
        self._book, self._keeper, self._rng = book, keeper, rng
        self._lock = threading.RLock()
        self._fresh()
        self._resume()

    def _fresh(self):
        self.at, self.night, self.number = "title", None, 0
        self.words = {}             # by question: what he said about it last, in his own words
        self.heard = []             # what he has grumbled about already
        self.notes = {"struck": {}, "seen": []}     # what the visitor has crossed out and looked at
        self.say = self.see = ""
        self.again = False          # not the first evening of this night

    # ------------------------------------------------------------------ keeping it

    def _keep(self):
        """Everything that has happened goes into the book at once. An evening that is over stays there until its last page is closed."""
        if self.night:
            self._book.going_on[self.number] = {"at": self.at, "night": self.night.pack(), "words": self.words, "heard": self.heard, "notes": self.notes, "again": self.again}
        self._book.now = self.number if self.night else 0
        self._book.save()

    def _resume(self):
        """The game was closed. If it was on one of the last pages of an evening, that is where it opens again; otherwise on the title page."""
        for n in list(self._book.going_on):
            if not self._read(n):
                del self._book.going_on[n]
        now = self._book.now
        if now in self._book.going_on and self._read(now).over:
            self._take_up(now)

    def _read(self, number: int):
        """The kept night, or nothing when it can't be gone on with."""
        kept = self._book.going_on.get(number) or {}
        try:
            night = Night.unpack(kept.get("night"))
        except ValueError:
            return None
        whole = night.number == number and (kept.get("at") in ENDS and ENDS[kept["at"]] == night.won if night.over else True)
        return night if whole else None

    def _take_up(self, number: int):
        kept = self._book.going_on[number]
        self._fresh()
        self.night, self.number, self.again = self._read(number), number, kept.get("again") is True
        self.at = kept["at"] if self.night.over else "room"
        words, heard = kept.get("words"), kept.get("heard")
        self.words = {s: w[:300] for s, w in words.items() if s in self.night.said and isinstance(w, str)} if isinstance(words, dict) else {}
        self.heard = [t for t in heard if isinstance(t, str) and t in PLACES] if isinstance(heard, list) else []
        self._note(kept.get("notes"))

    def _note(self, given):
        given = given if isinstance(given, dict) else {}
        struck = given.get("struck") if isinstance(given.get("struck"), dict) else {}
        seen = given.get("seen") if isinstance(given.get("seen"), list) else []
        out = {s: [v for v in SIGNS[s]["values"] if v in struck[s]] for s in SIGNS if isinstance(struck.get(s), list)}
        self.notes = {"struck": {s: v for s, v in out.items() if v}, "seen": [t for t in PLACES if t in seen]}

    # ------------------------------------------------------------------ what the page can see

    def public(self) -> dict:
        """A copy: it is written down for the page after the lock is gone, and by then somebody may have asked the next question."""
        with self._lock:
            return copy.deepcopy({"at": self.at, "nights": [self._entry(n) for n in NIGHTS], "last": LAST, "signs": SIGNS, "guests": [{"id": g, **{k: v for k, v in f.items() if k != "light"}} for g, f in GUESTS.items()],
                    "night": self._evening() if self.at not in ("title", "outside") else None, "outside": self._outside() if self.at == "outside" else None, "say": self.say, "see": self.see})

    def _entry(self, n: int) -> dict:
        """A night on the title page."""
        entry, kept = self._book.nights.get(n), self._read(n)
        going_on = bool(kept and not kept.over)
        out = {"number": n, "name": NIGHTS[n]["name"], "when": NIGHTS[n]["when"], "open": self._book.open_to(n), "going_on": going_on, "won": bool(entry and entry["won"]), "lost": bool(entry and not entry["won"])}
        if entry:
            out["tries"] = entry["tries"]
            out["proved"], out["provable"], out["tide"] = entry["proved"], entry["provable"], entry["tide"]
            if entry["won"]:
                out["guest"], out["name_of"] = NIGHTS[n]["guest"], GUESTS[NIGHTS[n]["guest"]]["name"]
        return out

    def _outside(self) -> dict:
        return {"number": self.number, "name": NIGHTS[self.number]["name"], **NIGHTS[self.number]["outside"]}

    def _evening(self) -> dict:
        n, facts = self.night, NIGHTS[self.number]
        out = {"number": self.number, "name": facts["name"], "room": facts["room"], "flood": facts["flood"], "tide": n.tide, "steps": TIDE, "wrong": WRONG_PROOF, "said": n.said, "right": n.right, "vain": n.vain, "words": self.words,
               "flooded": n.flooded, "over": n.over, "notes": self.notes, "places": {k: self._place(p) for k, p in places(self.number).items()}}
        if n.over:
            out["end"] = self._end()
        return out

    def _place(self, p: dict) -> dict:
        return {"name": p["name"], "near": p.get("near", ""), "see": p["see"] if isinstance(p["see"], list) else [p["see"]], "alt": p.get("alt", "")}

    def _end(self) -> dict:
        n, facts, guest = self.night, NIGHTS[self.number], GUESTS[self.night.guest]
        asked, lies = len(n.said), [s for s in SIGNS if n.story(s) != n.truth(s)]
        questions = f"You asked {COUNT[asked]} question{'' if asked == 1 else 's'}" if asked else "You didn't ask him a single thing"
        wrongly = f" {big(COUNT[min(n.failed, 8)])} thing{'' if n.failed == 1 else 's'} you showed him proved nothing." if n.failed else ""
        out = {"won": n.won, "card": GUESTS[n.card]["name"]}
        if self.at == "lost":
            against = next((next(iter(p["where"].values())) for p in facts["evidence"] if speaks_against(p, GUESTS[n.card][p["sign"]])), "The sea doesn't wait for another.")
            told = [s for s in lies if s in n.said]
            out.update(facts["lost"], wrong=f"{GUESTS[n.card]['name']}'s card drops out of the slot again. It was the wrong one. {against}",
                       count=f"He lied to you {TIMES[len(told)]}. " + (f"You proved it {TIMES[len(n.right)]}." if n.right else "You never proved it.") + wrongly if told else questions + "." + wrongly)
            return out
        proofs = {p["sign"]: p["short"] for p in facts["evidence"]}
        out["guest"] = n.guest
        out["lies"] = [{"said": big(SIGNS[s]["values"][n.story(s)]), "short": proofs[s] if any(p["sign"] == s and speaks_against(p, n.story(s)) for p in facts["evidence"]) else "Nothing in the room gave that one away.",
                        "how": "You proved it." if s in n.right else "You couldn't prove it." if s in n.vain else "You let it pass." if s in n.said else "You never asked."} for s in lies]
        out["blamed"] = f"All three of them pointed to {GUESTS[n.blame]['name']}."
        if self.at == "shown":
            out.update(title=f"It was {guest['name']}, {guest['light']}", alt=facts["open"]["alt"], text=[facts["was"], facts["quicker"]])
        elif self.at == "open":
            out.update(facts["open"])
        else:
            out.update(facts["home"], missing=facts["missing"], count=f"{questions}, and the sea was on step {n.tide} of {TIDE}.{wrongly}", last=self.number == LAST)
        return out

    # ------------------------------------------------------------------ coming and going

    def arrive(self, number) -> dict:
        """The visitor stands on the sand in front of the house. Upstairs somebody starts thinking about whom to blame."""
        with self._lock:
            if not isinstance(number, int) or isinstance(number, bool) or not self._book.open_to(number):
                raise NotNow("That night hasn't come yet.")
            if self.night and self.night.over:
                self._book.going_on.pop(self.number, None)
            kept = self._read(number)
            if kept and not kept.over:                      # an evening that was left goes on where it was
                self._take_up(number)
                self.see = "You are back in his room, and everything is as you left it." + (" The water is over the floor. There is time for one card." if self.night.flooded else "")
                self._keeper.get_ready(self.night, self.heard, self.words.values())
            else:
                self._stand_outside(number)
            self._keep()

    def _stand_outside(self, number: int):
        self._book.going_on.pop(number, None)
        self._fresh()
        self.at, self.number, self.again = "outside", number, number in self._book.nights
        self._keeper.think_it_over(NIGHTS[number]["guest"], offer(number, self._book.gone(besides=number), self._rng))

    def enter(self) -> dict:
        with self._lock:
            number = self.number
            if self.at != "outside":
                raise NotNow("You are not standing outside.")
        blame, by = self._keeper.whom_he_blames()
        with self._lock:
            if self.at != "outside" or self.number != number:
                raise NotNow("You are not standing outside.")
            logger.info(f"Night {number}: the keeper has made up his mind ({by}).")
            self.night, self.at = Night(number, blame), "room"
            self._keeper.get_ready(self.night)
            self.say = self._keeper.written(lines.GREET_AGAIN if self.again else lines.GREET[number])
            self.see = "The voice comes out of the brass pipe beside the coats. His rules hang above them. Touch what you like: looking is free." if number == 1 and not self.again else ""
            self._keep()

    def again_from_the_start(self) -> dict:
        """The same night once more, whether it was over or not. He has had time to think of somebody else."""
        with self._lock:
            if not self.night:
                raise NotNow("There is nothing to start again.")
            self._stand_outside(self.number)
            self.again = True
        self.enter()

    def leave(self) -> dict:
        """Back to the title page. An evening that isn't over waits in the book, one that is over is closed."""
        with self._lock:
            if self.night and self.night.over:
                self._book.going_on.pop(self.number, None)
            self._fresh()
            self._keep()

    def let_out(self) -> dict:
        with self._lock:
            if self.at != "open":
                raise NotNow("There is nobody to let out.")
            self.at = "home"
            self._keep()

    def show_who(self) -> dict:
        with self._lock:
            if self.at != "lost":
                raise NotNow("Not yet.")
            self.at = "shown"
            self._book.was_shown(self.number)
            self._keep()

    # ------------------------------------------------------------------ in the room

    def _in_the_room(self) -> Night:
        if self.at != "room" or not self.night:
            raise NotNow("You are not in his room.")
        return self.night

    def look(self, thing) -> dict:
        """Something was touched. What there is to see the page knows already; he may have something to say to it, once."""
        with self._lock:
            n = self._in_the_room()
            if not isinstance(thing, str) or thing not in places(self.number):
                raise NotNow("There is no such thing in the room.")
            if thing not in self.notes["seen"]:
                self.notes["seen"].append(thing)
            self.say = ""
            if thing not in self.heard and not n.flooded:
                self.heard.append(thing)
                self.say = self._keeper.grumbles(self.number, thing)[0]
            self._keep()

    def ask(self, sign) -> dict:
        with self._lock:
            n = self._in_the_room()
            if sign not in SIGNS:
                raise NotNow("That is not one of the four questions.")
            if sign in n.said:
                return self._repeat(sign)
            before = n.tide
            value = n.ask(sign)
            first = len(n.said) == 1 and self.number == 1 and not self.again
            self.see = "If something in the room says otherwise, call it a lie and show him." if first else ""
            self._sea(before)
            self._keep()                                    # what was asked is asked, even if the window is closed before he has finished speaking
        line = self._keeper.answers(sign, value)[0]
        with self._lock:
            if self.night is n:
                self.words[sign] = self.say = line
                self._keep()

    def _repeat(self, sign):
        """He is asked the same again. He doesn't like it, and it costs nothing."""
        n = self.night
        value = n.right.get(sign, n.said[sign])
        word = SIGNS[sign]["values"][value]
        self.say, self.see = self._keeper.written(lines.AGAIN_RIGHT if sign in n.right else lines.AGAIN, word=word, Word=big(word)), "You have asked him that before. It costs nothing."
        self._keep()

    def doubt(self, sign) -> dict:
        """An answer is called a lie. He wants to see what says so."""
        with self._lock:
            n = self._in_the_room()
            if n.flooded or sign not in n.said or sign in n.right:
                raise NotNow("There is nothing to doubt there.")
            self.say = self._keeper.written(lines.DARE)
            self.see = f"Which thing in the room proves it? If it proves nothing, the sea comes up {COUNT[WRONG_PROOF]} steps."

    def show(self, sign, thing) -> dict:
        with self._lock:
            n = self._in_the_room()
            before = n.tide
            found = n.show(sign, thing if isinstance(thing, str) else "")
            if not found:
                self.say, self.see = self._keeper.written(lines.NO_PROOF), f"That proves nothing. The sea comes up {COUNT[WRONG_PROOF]} steps."
                self._sea(before)
                self._keep()
                return
            self.see = found["where"][thing]
            self._keep()
        line = self._keeper.puts_right(sign, n.truth(sign), thing)[0]
        with self._lock:
            if self.night is n:
                self.words[sign] = self.say = line
                self._keep()

    def _sea(self, before: int):
        """What the visitor notices of the water after it has come up."""
        n, left = self.night, TIDE - self.night.tide
        if not left:
            self.see = "The water is over the floor, and some of the cards are swimming in it. He has stopped answering. There is time for one card."
        elif left < 3:
            self.see = (self.see + (" One more step and the sea is on the floor." if left == 1 else " Two more steps and the sea is on the floor.")).strip()
        elif before < 2 <= n.tide:
            self.see = (self.see + " The sea is round the legs of the house.").strip()

    def tell(self, text) -> dict:
        """Something typed. It is only taken for a question, and paid for, when the words and the model agree on what it asks."""
        with self._lock:
            n = self._in_the_room()
            text = ears.clean(text)
            if not text or n.flooded:
                raise NotNow("He has stopped answering." if n.flooded else "You haven't said anything.")
            self.see = ""
            meant = ears.signs(text)
            if ears.calls_him_a_liar(text):
                open_ones = [s for s in n.said if s not in n.right]
                about = [s for s in meant if s in open_ones] or (open_ones if len(open_ones) == 1 else [])
                if about:
                    self.doubt(about[0])
                    return {"doubt": about[0]}
                self.say = self._keeper.written(lines.WHICH if n.said else lines.NOTHING_YET)
                return
            if ears.asks_the_name(text):
                self.say = self._keeper.written(lines.NAME)
                return
        sign, sure = self._which(meant, self._keeper.hears(text), text)
        if sure:
            self.ask(sign)
            return {"asked": sign}
        if sign:
            with self._lock:
                self.say = self._keeper.written(lines.UNSURE, about=lines.ABOUT[sign])
                self.see = "If you were, press the question. It costs nothing until you do."
            return {"unsure": sign}
        line = self._keeper.chats(text)[0]
        with self._lock:
            if self.night is n and self.at == "room":
                self.say = line

    @staticmethod
    def _which(meant: list, said: str, text: str) -> tuple:
        """(the question that was typed, whether that is certain). meant: what the words say. said: what the model says, "" for none of the four, "?" for no model."""
        if ears.about_somebody_else(text):
            return (meant[0] if meant else ""), False
        if said == "?":
            return (meant[0] if meant else ""), len(meant) == 1
        if said in meant:
            return said, True
        if meant:
            return meant[0], False
        return (said if said and "?" in text else ""), False

    def put_in(self, card) -> dict:
        with self._lock:
            n = self._in_the_room()
            won = n.put_in(card if isinstance(card, str) else "")
            self.at = "open" if won else "lost"
            self.say, self.see = "" if won else self._keeper.written(lines.BYE), ""
            self._book.write_in(n, len(provable(self.number, n.blame)))
            self._keep()

    def note(self, given) -> dict:
        """What the visitor has crossed out or looked at. It changes nothing but the page."""
        with self._lock:
            self._in_the_room()
            self._note(given)
            self._keep()
