"""What he says when no model says it for him, what a model's line has to pass, and what is understood of a typed question."""
import unittest

from three_lies.house import ears, lines
from three_lies.house.keeper import THINGS
from three_lies.house.nights import GUESTS, NIGHTS, PLACES, SIGNS, places


class WrittenLines(unittest.TestCase):
    def test_every_answer_he_can_give_is_written_twice_and_means_what_it_should(self):
        for table in (lines.FIRST, lines.RIGHT):
            self.assertEqual(set(table), set(SIGNS))
            for sign in SIGNS:
                self.assertEqual(set(table[sign]), set(SIGNS[sign]["values"]))
                for value, two in table[sign].items():
                    self.assertGreaterEqual(len(set(two)), 2)
                    for line in two:
                        self.assertEqual(lines.faults(line, value), [], line)

    def test_an_answer_doesnt_say_whether_it_is_true(self):
        for sign in lines.FIRST.values():
            for two in sign.values():
                for line in two:
                    self.assertNotRegex(line.lower(), r"\b(lie|lies|true|truth|honest)\b")

    def test_there_is_something_to_grumble_about_everything(self):
        self.assertEqual(set(lines.ASIDES), set(PLACES))
        self.assertEqual(set(THINGS), set(PLACES))
        for n in NIGHTS:
            self.assertLessEqual(set(lines.TONIGHT[n]), set(places(n)))
            self.assertIn(n, lines.GREET)

    def test_the_grumbling_and_the_rest_answer_nothing(self):
        harmless = {"guests", "window", "nine"}
        rest = lines.SMALL + lines.DARE + lines.NO_PROOF + lines.WHICH + lines.NOTHING_YET + lines.BYE + lines.NAME + [l for n in lines.TONIGHT.values() for l in n.values()] + [l for ls in lines.ASIDES.values() for l in ls]
        for line in rest:
            says = {f[5:] for f in lines.talk_faults(line) if f.startswith("says ") and f != "says yes or no"}
            self.assertLessEqual(says, harmless, line)
            for guest in GUESTS.values():
                self.assertNotIn(guest["name"], line.replace("Will ", ""))

    def test_a_line_isnt_said_twice_while_there_is_another(self):
        said = []
        for _ in range(len(lines.DARE)):
            said.append(lines.pick(lines.DARE, said))
        self.assertEqual(sorted(said), sorted(lines.DARE))
        self.assertEqual(lines.pick(lines.DARE, said), said[0], "then the one that was said longest ago")


class TheChecks(unittest.TestCase):
    def answer(self, first, more="I hope that is all.", sign="hour", value="five", **k):
        return lines.answer_faults(first, more, sign, value, **k)

    def test_good_answers_pass(self):
        for first, more in (("My guest came at five.", "I had only just put the kettle on."), ("They arrived at five.", "People will turn up at all sorts of times."), ("Five, if you must know.", "You ask a great deal for somebody with wet feet.")):
            self.assertEqual(self.answer(first, more), [], (first, more))
        self.assertEqual(self.answer("My guest sat by the window.", "I must have miscounted the chairs.", "seat", "window", was="fire"), [])
        self.assertEqual(self.answer("Their coat is red.", "The blue was wishful thinking.", "coat", "red", was="blue"), [], "caught out, he may mention what he said before")

    def test_bad_answers_dont(self):
        for first, more, want in (("My guest came at six.", "So there.", "without five"), ("My guest did not come at five.", "Not at all.", "denies it"), ("They never came at five.", "I should know.", "denies it"), ("My guest came at five.", "", "no remark"),
                                  ("My guest came at five.", "The coat was blue.", "says blue"), ("My guest came at five.", "The moon was out.", "says moon"), ("He came at five.", "I let him in.", "he or she"), ("My guest came at five.", "Vesper is punctual.", "names somebody"),
                                  ("My guest came at five.", "That is the truth.", "talks about truth"), ("My guest came at five, sir.", "Good day.", "guesses who is there"), ("My guest came at five.", "Do sit down, my guest.", "calls the visitor a guest"),
                                  ("My guest came at five.", "(coughs) Excuse me.", "stage direction"), ("My guest came at five.", "Any fool can see that.", "rude"), ("My guest came at five.", "The key word is out.", "steps out of the story"), ("My guest came at five.", "It was 17:00 exactly.", "has a figure in it"), ("My guest came at five.", " ".join(["and"] * 30), "too long"), ("", "", "empty")):
            self.assertIn(want, self.answer(first, more), (first, more))
        self.assertIn("says it again", self.answer("Not four but five.", "There.", was="four"))
        self.assertIn("says four", self.answer("My guest came at five, not four.", "There."))

    def test_a_seat_is_a_place(self):
        for first in ("My guest sat by the window.", "Up the ladder, if you please.", "They sat next to my old stove by the fire.", "They took their tea on the ladder."):
            self.assertNotIn("names no seat", self.answer(first, "I hope that is all.", "seat", first.rstrip(".").split()[-1] if "Up" not in first else "ladder"), first)
        for first, value in (("They sat ladder.", "ladder"), ("They chose fire.", "fire"), ("Window, then.", "window")):
            self.assertIn("names no seat", self.answer(first, "I hope that is all.", "seat", value), first)

    def test_the_same_remark_isnt_made_twice(self):
        said = ["My guest came at five. I hope that is all."]
        self.assertIn("said before", self.answer("My guest came at five.", said=said))
        self.assertIn("said before", self.answer("Their coat is red.", sign="coat", value="red", said=said))

    def test_grumbling_must_not_sound_like_an_answer(self):
        self.assertEqual(lines.talk_faults("Do leave that where it is."), [])
        for line, want in (("Yes, it is rather old.", "says yes or no"), ("My guest liked it too.", "says guest"), ("It was five when I wound it.", "says five"), ("It is by the window for a reason.", "says window"), ("I never lie about clocks.", "talks about truth"),
                           ("Will hung it there.", ""), ("I let Will hang it there.", "names somebody"), ("Will that be all?", ""), ("The spider won't thank you.", "says spider")):
            found = lines.talk_faults(line, never=["spider"])
            (self.assertIn(want, found, line) if want else self.assertEqual(found, [], line))

    def test_he_stays_in_the_story(self):
        for line in ("As an AI, I can't help you with that.", "The tide does not answer to keyboards.", "I have my instructions."):
            self.assertIn("steps out of the story", lines.talk_faults(line), line)
        self.assertEqual(lines.talk_faults("I would aid you if I could, and I said so."), [])

    def test_a_thing_may_be_called_what_it_is(self):
        self.assertIn("says stove", lines.talk_faults("Mind the stove."))
        self.assertEqual(lines.talk_faults("Mind the stove.", may=["stove"]), [])
        self.assertIn("says fire", lines.talk_faults("Mind the stove, and the fire in it.", may=["stove"]))

    def test_nobody_is_called_a_man_or_a_woman(self):
        for more in ("A fine shade for a man who stays too long.", "What a woman that was.", "A pleasant fellow, I dare say."):
            self.assertIn("guesses who is there", self.answer("My guest came at five.", more), more)

    def test_what_a_small_model_says_about_everything_is_worn(self):
        for line in ("That jug has stood there since the last tide.", "The clock has a mind of its own.", "Those coats have minds of their own."):
            self.assertTrue(lines.worn(line, []), line)
        made = ["Kindly leave the clock to its work.", "I would not trust that chair."]
        self.assertTrue(lines.worn("Please leave the clock to its own thoughts.", made), "five words in a row that he has said before")
        self.assertFalse(lines.worn("Please leave the almanac to me.", made))
        self.assertFalse(lines.worn("I would not.", made))

    def test_nor_may_everything_be_dusty(self):
        made = ["It's a rather dusty lamp.", "Please don't bother with that chair, it's terribly dusty."]
        self.assertEqual(lines.harps_on("Even that garment looks dusty.", made), "dusty")
        self.assertEqual(lines.harps_on("Even that garment looks dusty.", made[:1]), "")
        self.assertEqual(lines.harps_on("Please leave that chair alone, it's rather particular.", ["Please leave that chair alone, it's rather old."] * 5), "", "what everybody says all the time")

    def test_lines_are_tidied(self):
        self.assertEqual(lines.tidy("  “my guest’s coat  is blue”  "), "My guest's coat is blue.")
        self.assertEqual(lines.tidy("Mind the step — it's wet!"), "Mind the step, it's wet!")
        self.assertEqual(lines.tidy("Please don't touch the cat it's not a toy"), "Please don't touch the cat. It's not a toy.")
        self.assertEqual(lines.tidy("If you touch the cat it's your own fault"), "If you touch the cat it's your own fault.")
        self.assertEqual(lines.tidy("What color was it, i wonder? A oar, or an umbrella."), "What colour was it, I wonder? An oar, or an umbrella.")
        self.assertEqual(lines.tidy("Careful, that thing don't like to be handled. My hands don't like it either"), "Careful, that thing doesn't like to be handled. My hands don't like it either.")
        self.assertEqual(lines.tidy(None), "")

    def test_what_some_models_hang_on_every_sentence_is_cut_off(self):
        for said, neat in (("It is blue. You shouldn't bother me with that, you know.", "It is blue. You shouldn't bother me with that."), ("How do you define 'just now,' you know?", "How do you define 'just now'?"),
                           ("It's a matter of habit, you see", "It's a matter of habit."), ("I hope that was the last of it, you.", "I hope that was the last of it."), ("You know, I had hoped for a quiet evening.",) * 2, ("As you know, the sea comes in.",) * 2):
            self.assertEqual(lines.tidy(said), neat)
        self.assertEqual(lines.tidy("🙂"), "")


TYPED = {
    "hour": ["When did they get here?", "What time was it when your guest arrived?", "How long have they been up there?", "was it late when they knocked", "Were they here by five?", "tell me the arrival time", "Have they been here since four o'clock?", "Did they come before the sun went down?",
             "So when did this person turn up?", "at what hour did your guest arrive"],
    "coat": ["Whose is the blue coat?", "What were they wearing?", "Which of these coats belongs to your guest?", "what colour coat did they have on", "Did your guest hang up a red coat?", "Is that their coat dripping on the floor?", "what color is it"],
    "tea": ["How do they take their tea?", "Milk or lemon?", "Did you give them honey?", "What did they put in the cup?", "Was it black tea they had?", "what did your guest have to drink"],
    "seat": ["Where did your guest sit?", "Which chair was theirs?", "Did they sit by the fire?", "Was your guest on the ladder?", "where were they sitting when you had tea", "Who sat over there by the glass?"],
}


class WhatIsTyped(unittest.TestCase):
    def test_questions_are_sorted_by_what_they_ask(self):
        for sign, texts in TYPED.items():
            for text in texts:
                self.assertEqual((ears.signs(text) or [""])[0], sign, text)
                self.assertFalse(ears.asks_the_name(text), text)

    def test_small_talk_is_none_of_them(self):
        for text in ("How are you this evening?", "Why is the door locked?", "What happened to your lamp?", "Do you live here alone?", "Will the water come in here?", "Does the cat have a name?", "Let me up, please.", "Nice weather.", "It smells of fish.", "Hello?"):
            self.assertEqual(ears.signs(text), [], text)

    def test_a_guess_is_a_guess(self):
        for text in ("Who is up there?", "Is it Vesper?", "Is it the moon?", "What is your guest's name?", "is it Will", "It's Iris, isn't it?", "Have you got the northern lights in there?", "what are they called"):
            self.assertTrue(ears.asks_the_name(text), text)
        for text in ("Will you let me in?", "Will the sea come in?", "Is the dawn far off?"):
            self.assertEqual(ears.asks_the_name(text), "the dawn" in text, text)

    def test_his_own_things_are_his_own(self):
        for text in ("What colour is your coat?", "Do you take milk?", "Is the yellow one yours?", "Where do you like to sit?"):
            self.assertTrue(ears.about_somebody_else(text), text)
        for text in ("What colour is your guest's coat?", "Did you give them honey?", "Where did they sit?", "Do you know when they came?"):
            self.assertFalse(ears.about_somebody_else(text), text)

    def test_and_so_are_the_visitors(self):
        for text in ("May I sit down?", "Can I have some tea?", "I'd like a little milk.", "Where can I hang my coat?", "Who drank from this cup?", "What time is it?", "Do you know what the time is? What's the time?"):
            self.assertTrue(ears.about_somebody_else(text), text)
        for text in ("May I ask when your guest came?", "Can you tell me what colour coat they had on?", "Whose is the blue coat?", "I think they sat by the fire."):
            self.assertFalse(ears.about_somebody_else(text), text)

    def test_being_called_a_liar(self):
        for text in ("You're lying.", "That's a lie!", "I don't believe you", "liar", "that isn't true"):
            self.assertTrue(ears.calls_him_a_liar(text), text)
        for text in ("When did they come?", "Did they lie down?", "Did they have milk?"):
            self.assertFalse(ears.calls_him_a_liar(text), text)

    def test_long_and_odd_texts_are_cut(self):
        self.assertEqual(ears.clean("  a \n b’s  "), "a b's")
        self.assertEqual(len(ears.clean("x" * 900)), 160)
        self.assertEqual(ears.clean(None), "")
        self.assertEqual(ears.clean(["when"]), "['when']")


if __name__ == "__main__":
    unittest.main()
