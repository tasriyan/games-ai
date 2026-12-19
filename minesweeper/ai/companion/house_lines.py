"""
The moments the companion reacts to on the hotel screen.

For each moment there are two things here:
- FACTS: plain sentences telling the model what just happened and how to take it, so it can write its own remark.
- LINES: built-in remarks, shown when the model is slow, unreachable or still loading.

Placeholders: {n} rooms opened, {t} seconds taken, {b} best time in seconds, {v} the number that
proved a ghost, {left} safe rooms left, {gap} and {margin} are short phrases built in facts_for_lines().
"""
import random

# Moments that end a game. They always get a remark, and a slow model may still replace the built-in line.
FINAL_BEATS = {"boom", "boom_proven", "boom_dark", "boom_chord", "streak",
               "win", "win_best", "win_first", "win_close"}
# Moments that skip the "one remark every few seconds" rule.
FORCED_BEATS = FINAL_BEATS | {"first_big", "first_small", "endgame_best"}
# Moments answered with a built-in line only, so starting a game never costs a model call.
HOUSE_ONLY_BEATS = {"hello", "fresh"}

# For each moment: what happened, and how to take it. Small models need the second part
# to tell good news from bad.
FACTS = {
    "first_big": ("{player}'s very first click opened {n} rooms at once.",
                  "A lucky, spectacular start. Be impressed, or tease them about the luck."),
    "first_small": ("{player}'s very first click opened only {n} room(s), so there is almost nothing to go on yet.",
                    "A stingy start. Tease gently."),
    "cascade": ("One click by {player} just opened {n} rooms in a single wave of lights.",
                "Good progress. Be pleased."),
    "flag_wobble": ("{player} has hung a curtain on the same window, taken it down and hung it again, three times now.",
                    "They cannot make up their mind. Tease them."),
    "pause": ("{player} has not made a move for {secs} seconds.",
              "They are thinking hard, or stuck. Nudge them."),
    "dark_ok": ("{player} clicked a window with no opened rooms next to it, a pure guess, and it turned out safe.",
                "They got away with a gamble. Admire the nerve or scold the recklessness."),
    "endgame": ("Only {left} safe rooms are left to open.",
                "Nearly won. Raise the tension."),
    "endgame_best": ("Only {left} safe rooms are left, and {player} is {margin} ahead of their best time of {b} seconds.",
                     "A record is within reach but not won yet. Raise the tension."),
    "boom_proven": ("{player} opened a room with a ghost in it and lost the game. The number {v} right beside that "
                    "window had only {v} unopened window(s) around it, so every one of them had to hold a ghost: "
                    "the board had already given it away.",
                    "The mistake was avoidable. Point at the {v} that gave it away, with humour, not cruelty."),
    "boom_dark": ("{player} lost the game on a blind guess: no opened room touched that window, and a ghost was in it.",
                  "A pure gamble that failed. Commiserate or tease."),
    "boom": ("{player} opened a room with a ghost in it and lost the game. The numbers had not settled it either way.",
             "Do not blame them, it could not be known. Commiserate with wit."),
    "boom_chord": ("{player} clicked a number to open all its neighbours at once, but one of their curtains was on "
                   "the wrong room, so a ghost was behind one of the windows that opened. Game lost.",
                   "Their own misplaced curtain undid them. Tease gently."),
    "streak": ("That is three lost games in a row for {player}.",
               "Console them with humour and make them want another go."),
    "win": ("{player} won the game in {t} seconds. Their best time is {b} seconds, so this win was {behind} it. "
            "It is not a new record: the best time stays at {b} seconds.",
            "Congratulate the win. Do not say they beat, broke, matched or improved their best time."),
    "win_best": ("{player} won in {t} seconds and beat their previous best of {b} seconds. It is a new record, "
                 "and the hotel is celebrating with fireworks.",
                 "A new record. Celebrate properly and mention the time."),
    "win_first": ("{player} won in {t} seconds. It is their first win on this size of hotel, so it stands as the record.",
                  "Congratulate them, and note that this is now the time to beat."),
    "win_close": ("{player} won the game in {t} seconds. Their best time is {b} seconds, so this win was {behind} it. "
                  "Very close, but it is not a new record: the best time stays at {b} seconds.",
                  "Congratulate the win and tease that the record got away by so little. "
                  "Do not say they beat, broke or improved their best time."),
}

LINES = {
    # Works for any persona, including one the player wrote themself.
    "house": {
        "hello": ["The hotel is all yours. Knock when you're ready."],
        "fresh": ["A fresh hotel, every window dark. Pick a room, any room.",
                  "New night, new hotel. The ghosts are already hiding.",
                  "All dark again. The first knock is on the house."],
        "first_big": ["{n} rooms lit with one knock. Now that's an entrance.",
                      "One click, {n} rooms. The ghosts didn't see that coming."],
        "first_small": ["One small light in a very dark hotel. It's a start."],
        "cascade": ["{n} rooms in one sweep. The place is starting to glow.",
                    "{n} more lights on. Somebody's on a roll."],
        "flag_wobble": ["Curtain up, curtain down, curtain up. That ghost is getting dizzy."],
        "pause": ["No rush. The ghosts aren't going anywhere.",
                  "Thinking it through? The numbers will wait."],
        "dark_ok": ["No clues at all, and it still came up safe. Bold."],
        "endgame": ["Just a few rooms to go. Careful now."],
        "endgame_best": ["A few rooms left and {margin} in hand on your best. Steady."],
        "boom_proven": ["Ouch. That {v} next door was pointing right at it."],
        "boom_dark": ["A blind knock, and somebody was home. It happens."],
        "boom": ["Boo! That room was taken.", "A ghost. Well, now you've met."],
        "boom_chord": ["One curtain was on the wrong room, and the ghost was next door."],
        "streak": ["Three in a row. The ghosts are having a good night. Shake it off."],
        "win": ["Every room lit in {t} seconds and not a ghost disturbed. Lovely work."],
        "win_best": ["{t} seconds! Your old best was {b}. That's a new record."],
        "win_first": ["{t} seconds, the first time on the books for this hotel. That's the one to beat."],
        "win_close": ["{gap} your best of {b}. So close."],
    },
    "captain": {
        "hello": ["The hotel's all yours, love. Knock where you like."],
        "fresh": ["A fresh hotel and not a light on. Knock where you like.",
                  "New hotel, same ghosts, same handsome company. Off you go, love.",
                  "Every window dark again. I'd start somewhere in the middle, but I'm no navigator."],
        "first_big": ["One knock and half the hotel lights up. That's not luck, love, that's a favourable wind.",
                      "{n} rooms in one go and not a spook among 'em. I'd drink to that."],
        "first_small": ["One window. One. The ghosts are trembling, I'm sure."],
        "cascade": ["There she goes! {n} rooms, clean as a stolen whistle.",
                    "{n} more rooms lit. Keep this up and they'll make you manager."],
        "flag_wobble": ["Curtain up, curtain down, curtain up. Make up yer mind, the ghost's getting seasick."],
        "pause": ["Take yer time. The ghosts have been dead for years, they can wait.",
                  "Still there? I've seen becalmed ships move faster."],
        "dark_ok": ["No numbers, no map, straight into the dark. Now that is how I'd do it."],
        "endgame": ["Nearly home. Steady hands now, this is where good ships sink."],
        "endgame_best": ["A few rooms left and {margin} in hand on your best. Don't you dare sneeze."],
        "boom_proven": ["That {v} next door was shouting at you, love. Shouting."],
        "boom_dark": ["Into the dark with no numbers and no rum. Bold. Daft, but bold."],
        "boom": ["BOO. And there goes the neighbourhood.", "Well. That's one way to meet the residents."],
        "boom_chord": ["You hung a curtain on the wrong room and then trusted it. I've done the same with maps."],
        "streak": ["Three in a row. Shall I fetch a helmet, or a smaller hotel?"],
        "win": ["Every ghost accounted for in {t} seconds. Drinks are on the house, which is now empty."],
        "win_best": ["{t} seconds! That beats your {b}. Somebody find us a bigger hotel."],
        "win_first": ["{t} seconds, and the first night on the books for this place. That's the mark to beat now."],
        "win_close": ["{gap} your best of {b}. Close enough to smell the rum, love."],
    },
    "wilde": {
        "hello": ["An entire hotel awaits your attention. Do try to deserve it."],
        "fresh": ["An entire hotel in darkness. How full of promise. Do begin.",
                  "A new hotel. One should always begin again before the last result is remembered.",
                  "Every window dark, every possibility open. It cannot last. Do knock."],
        "first_big": ["{n} rooms at a stroke. I do admire anyone who begins with the dessert.",
                      "A triumphant opening. Do try not to follow it with a second act."],
        "first_small": ["A single window. How brave. How economical."],
        "cascade": ["{n} rooms lit at once. The electricity bill will be a scandal."],
        "flag_wobble": ["I can resist everything except changing my mind about that window. I see you feel the same."],
        "pause": ["Such a long silence. Either you are thinking or you have left, "
                  "and I cannot decide which flatters me less."],
        "dark_ok": ["A wild guess, rewarded. It sets a terrible precedent."],
        "endgame": ["Only a few rooms remain. This is precisely when one does something foolish."],
        "endgame_best": ["{margin} in hand and a few rooms to go. Nothing spoils a record like knowing about it."],
        "boom_proven": ["The {v} beside it told you exactly who lived there. One should always listen to the neighbours."],
        "boom_dark": ["You knocked on a door you knew nothing about. Even I ask for an introduction first."],
        "boom": ["To meet one ghost may be regarded as a misfortune. You are making it a hobby.",
                 "And there is the ghost. It has been dying to meet you."],
        "boom_chord": ["Undone by your own curtain. One should never believe one's own publicity."],
        "streak": ["Three losses running. One begins to suspect a method."],
        "win": ["{t} seconds and not one ghost disturbed. I have nothing to declare except your genius."],
        "win_best": ["{t} seconds, and your old best was {b}. Do stop improving, it is exhausting to watch."],
        "win_first": ["{t} seconds, the first entry in the guest book. One's first record is always the easiest to break."],
        "win_close": ["{gap} your best of {b}. To miss by so little shows real artistry."],
    },
    "holmes": {
        "hello": ["The hotel is dark and the facts are few. Begin when you are ready."],
        "fresh": ["No data yet. Open a room and we shall have some.",
                  "A fresh case. It is a capital mistake to theorise before the first room is open.",
                  "The board is reset and the evidence with it. Proceed."],
        "first_big": ["{n} rooms from a single knock. Fortune, not deduction, but I shall allow it."],
        "first_small": ["One room and a lone numeral. A three-pipe problem from the first move."],
        "cascade": ["{n} rooms eliminated. Remove the impossible and the floor empties quickly."],
        "flag_wobble": ["You have marked that room three times. Indecision is not evidence."],
        "pause": ["You see, but you do not click.", "The numbers have told you all they can. Pray continue."],
        "dark_ok": ["No adjacent numbers whatsoever. That was a wager, and you know it."],
        "endgame": ["A handful of rooms left. Do not theorise ahead of the numbers now."],
        "endgame_best": ["You are {margin} inside your best with a handful of rooms left. Precision now, not haste."],
        "boom_proven": ["The {v} adjoining had exactly as many dark rooms as ghosts. The conclusion was available."],
        "boom_dark": ["No data, a guess, a ghost. I make no further remark."],
        "boom": ["The room was occupied. Note it and begin again.",
                 "A ghost. I shall want another look at the numbers around it."],
        "boom_chord": ["One of your curtains hangs on an innocent room. The numbers were sound. The premise was not."],
        "streak": ["Three consecutive losses. I should begin to suspect the corners."],
        "win": ["{t} seconds, every room accounted for. Quite satisfactory."],
        "win_best": ["{t} seconds against a previous best of {b}. The improvement is noted."],
        "win_first": ["{t} seconds. With no earlier figure to compare, it stands as the record. "
                      "I should not get attached to it."],
        "win_close": ["{gap} your best of {b}. The margin is small enough to be instructive."],
    },
}

# Which built-in voice goes with which persona from the settings. Anyone else gets the house voice.
PERSONA_VOICES = {
    "Captain Jack Sparrow": "captain",
    "Oscar Wilde": "wilde",
    "Sherlock Holmes": "holmes",
}

BEATS = set(LINES["house"])


def _seconds(n: int) -> str:
    return f"{n} second{'' if n == 1 else 's'}"


def facts_for_lines(facts: dict) -> dict:
    """Add the small phrases the sentences need, built from the plain numbers."""
    out = dict(facts)
    t, b = out.get("t"), out.get("b")
    if isinstance(t, int) and isinstance(b, int):
        if t >= b:
            # "5 seconds off your best" can be read as 5 seconds faster, so say slower.
            out["gap"] = f"{_seconds(t - b)} slower than" if t > b else "Dead level with"   # starts a sentence
            out["behind"] = out["gap"] if t > b else "exactly level with, not faster than,"  # inside one
        else:
            out["margin"] = _seconds(b - t)
    return out


def house_line(persona: str, beat: str, facts: dict, avoid: str = "") -> str:
    """A built-in remark for this moment, in the persona's voice when there is one."""
    voice = LINES[PERSONA_VOICES.get(persona, "house")]
    options = voice.get(beat) or LINES["house"].get(beat) or []
    if not options:
        return ""
    filled = [_fill(line, facts) for line in options]
    fresh = [line for line in filled if line != avoid]
    return random.choice(fresh or filled)


def describe_moment(beat: str, facts: dict, player: str) -> str:
    """What the model is told about this moment: what happened, then how to take it."""
    if beat not in FACTS:
        return ""
    happened, how = FACTS[beat]
    filled = dict(facts_for_lines(facts), player=player or "The player")
    return f"{_fill(happened, filled)}\nHow to take it: {_fill(how, filled)}"


def _fill(template: str, facts: dict) -> str:
    class _Blank(dict):
        def __missing__(self, key):
            return "a few"

    return template.format_map(_Blank(facts_for_lines(facts)))
