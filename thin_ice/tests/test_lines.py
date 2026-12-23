"""The three across the pond: their built-in lines, and the checks a model's line has to pass before it is said."""
import random
import unittest

from thin_ice.bank.lines import (
    ASK_THE_MODEL, CONTEXTS, ENDINGS, MAX_CHARS, MOMENTS, ON_A_MOVE, OPPONENTS, PIECES, SMALL_TALK, built_in_line, built_in_lines,
    clean_vars, describe, fair, moved_piece, public_opponents, tidy, true_to_move, usable)

NO_PIECE = {"piece": ""}
BISHOP = {"piece": "bishop"}


class BuiltInTest(unittest.TestCase):
    def test_everyone_has_something_to_say_at_every_moment(self):
        self.assertEqual(list(OPPONENTS), ["nils", "greta", "ferryman"])
        for who, opponent in OPPONENTS.items():
            for moment in list(MOMENTS) + ["shrug"]:
                self.assertTrue(opponent["lines"].get(moment), f"{who} has nothing for {moment}")
            self.assertGreaterEqual(len(opponent["lines"]["quiet"]), 6, f"{who} would repeat on quiet turns")
            self.assertGreaterEqual(len(SMALL_TALK[who]), 10)
        for moment in ON_A_MOVE:
            self.assertIn("won" if moment == "mate" else moment, MOMENTS)
        for moment in CONTEXTS + ASK_THE_MODEL + ENDINGS:
            self.assertIn(moment, MOMENTS)

    def test_every_built_in_line_passes_the_checks_a_models_line_must(self):
        for who, opponent in OPPONENTS.items():
            for moment, lines in opponent["lines"].items():
                for piece in PIECES:
                    for line in built_in_lines(who, moment, {"piece": piece}) if moment != "shrug" else lines:
                        self.assertLessEqual(len(line), MAX_CHARS, line)
                        self.assertNotIn("{", line)
                        if moment == "shrug":
                            self.assertTrue(fair(line), line)
                        else:
                            self.assertTrue(usable(line, moment, {"piece": piece}), f"{who}, {moment}: {line}")

    def test_a_line_that_needs_a_piece_is_left_out_when_none_is_known(self):
        with_piece = built_in_lines("nils", "took", BISHOP)
        without = built_in_lines("nils", "took", NO_PIECE)
        self.assertIn("Got your bishop! He can sit with Greta.", with_piece)
        self.assertEqual(len(with_piece), len(without) + 2)
        self.assertTrue(all("{" not in line and "bishop" not in line for line in without))
        self.assertEqual(clean_vars({"piece": "queen"}), {"piece": "queen"})
        self.assertEqual(clean_vars({"piece": "king"}), NO_PIECE, "a king is never taken")
        self.assertEqual(clean_vars({"piece": 7}), NO_PIECE)
        self.assertEqual(clean_vars("bishop"), NO_PIECE)

    def test_a_line_just_said_is_not_said_again_while_there_are_others(self):
        rng = random.Random(4)
        said = []
        for _ in range(len(OPPONENTS["greta"]["lines"]["quiet"])):
            said.append(built_in_line("greta", "quiet", NO_PIECE, avoid=said, rng=rng))
        self.assertEqual(len(set(said)), len(said))
        self.assertIn(built_in_line("greta", "quiet", NO_PIECE, avoid=said, rng=rng), said, "and when there are none left, one comes round again")
        self.assertEqual(built_in_line("ferryman", "castle", NO_PIECE, avoid=["The king goes below deck."]), "The king goes below deck.")

    def test_the_page_is_told_who_they_are_but_not_how_they_are_prompted(self):
        public = public_opponents()
        self.assertEqual([o["key"] for o in public], ["nils", "greta", "ferryman"])
        self.assertEqual([o["name"] for o in public], ["Nils", "Greta", "The Ferryman"])
        for o in public:
            self.assertEqual(set(o), {"key", "name", "bank", "temper"})

    def test_a_moment_is_told_as_the_opponents_own_thought(self):
        self.assertEqual(describe("took", BISHOP), "I have just taken your bishop.")
        self.assertEqual(describe("lost", NO_PIECE), "You have just taken my piece.")
        self.assertTrue(describe("won", NO_PIECE).startswith("I have won this game and you have lost it"))
        self.assertTrue(describe("gaveup", NO_PIECE).endswith("You have won it."))


class TidyTest(unittest.TestCase):
    def test_only_the_spoken_words_are_left(self):
        self.assertEqual(tidy('<think>She wants a line.</think>\n"Tea is hot, dear."'), "Tea is hot, dear.")
        self.assertEqual(tidy("Greta: *pours* Tea is hot (smiles) , dear ."), "Tea is hot, dear.")
        self.assertEqual(tidy("The Ferryman: Ask the ice.\nSecond line."), "Ask the ice.")
        self.assertEqual(tidy("Brr \u2744\ufe0f my hands \U0001F976 are cold"), "Brr my hands are cold")
        self.assertEqual(tidy("<think>never finished"), "")
        self.assertEqual(tidy(None), "")
        self.assertEqual(tidy(12), "12")

    def test_a_long_answer_is_cut_at_a_sentence_if_there_is_one(self):
        long = "The kettle is on the stove now. " + "And I have a great deal more to say about the pond and the reeds and the weather. " * 3
        self.assertEqual(tidy(long, 60), "The kettle is on the stove now.")
        cut = tidy("word " * 60, 40)
        self.assertTrue(cut.endswith("…") and len(cut) <= 41, cut)


class ChecksTest(unittest.TestCase):
    def ok(self, text, moment="quiet", facts=NO_PIECE, **more):
        self.assertTrue(usable(text, moment, facts, **more), text)

    def no(self, text, moment="quiet", facts=NO_PIECE, **more):
        self.assertFalse(usable(text, moment, facts, **more), text)

    def test_an_ordinary_remark_is_fine(self):
        self.ok("My hands are freezing and I want cocoa.")
        self.ok("The ice talks, if you listen.")
        self.ok("You think you can knit while I guard my tea?")

    def test_not_words_not_polite_or_the_workings_of_a_reply(self):
        for text in ("", "...", "You are a stupid fool.", "Shut up and move.", '{"say": "hello"}', "A | B | C", "<b>Hello</b>", "one [two] three",
                     "You took my horse? Now I will take your head!", "Your king will drown.", "I will kill your queen."):
            self.assertFalse(fair(text), text)
            self.no(text)

    def test_too_long_or_reading_the_board_aloud(self):
        self.no("one " * 23)
        self.ok("one " * 22)
        self.no("I have 3 pawns left.")
        self.no("You will never get cold if I push my pawn to h6.")
        self.no("Nxe5 looks good to me.")
        self.no("I think option B is best.")
        self.no("The player is taking a long time.")
        self.ok("A pawn each, and the afternoon still to go.")

    def test_nobody_has_won_until_the_game_is_over(self):
        for text in ("I win!", "You lost, dear.", "Game over.", "That is checkmate.", "It's over for you."):
            self.no(text)
            self.no(text, "took", BISHOP)
        self.ok("Checkmate. The water was always there.", "won")
        self.ok("You can't stop me from winning right now.")

    def test_check_is_only_said_when_there_is_one(self):
        self.no("Check! Run!")
        self.no("Check! Run!", "took", BISHOP)
        self.ok("Check! Run!", "check")
        self.ok("That check doesn't count.", "checked")

    def test_taking_is_only_said_when_something_was_taken_and_the_right_way_round(self):
        self.no("I took your bishop!")
        self.no("You lost a piece there.")
        self.ok("I took your bishop!", "took", BISHOP)
        self.no("You took my bishop!", "took", BISHOP)
        self.ok("You took my bishop. It was cold anyway.", "lost", BISHOP)
        self.no("I took your bishop.", "lost", BISHOP)
        self.no("Your knight can have tea with me.", "took", BISHOP)
        self.no("My rook! Give it back.", "lost", BISHOP)
        self.ok("That one is mine now.", "took", NO_PIECE)
        self.no("Your knight is mine now.", "took", NO_PIECE)

    def test_the_end_of_a_game_is_not_handed_to_the_wrong_side(self):
        self.ok("He fell in! I won!", "won")
        self.no("Well done, you won!", "won")
        self.no("Congratulations, dear.", "youquit")
        self.ok("Well played. You read the ice better than I did.", "beaten")
        self.no("I won, as I always do.", "beaten")
        self.no("You lost, but you tried.", "gaveup")
        self.no("I won.", "draw")
        self.no("You won.", "draw")
        self.ok("Nobody in the water. A fair afternoon.", "draw")
        self.no("Checkmate. Now your king is swimming.", "beaten")
        self.ok("Checkmate. Now my king is swimming.", "beaten")
        self.no("My poor king is all wet!", "won")
        self.ok("Your king is all wet! Get him a blanket.", "won")
        self.no("Your king stays dry and so does mine.", "gaveup")

    def test_who_is_ahead_is_not_said_the_wrong_way_round(self):
        self.ok("I am well ahead, you know.", lead="me")
        self.no("I am well ahead, you know.", lead="you")
        self.no("I am well ahead, you know.", lead="even")
        self.no("You have the upper hand, dear.", lead="me")
        self.ok("You have the upper hand, dear.", lead="you")
        self.no("I'm losing.", lead="me")
        self.ok("I am well ahead, you know.", lead=None)

    def test_the_same_remark_twice_is_once_too_many(self):
        said = ["My hands are freezing and I want cocoa."]
        self.no("My hands are freezing and I want cocoa!", recent=said)
        self.no("My hands are freezing and my nose is running.", recent=said)
        self.no("Hurry, it is late and I want cocoa.", recent=["It is cold and I want cocoa."])
        self.no("I want cocoa and my freezing hands hurt.", recent=said)
        self.ok("There is a fish under the ice.", recent=said)

    def test_a_line_that_says_which_piece_moves_names_the_one_that_moved(self):
        self.assertEqual([moved_piece(san) for san in ("Nf3", "e4", "exd5", "O-O", "O-O-O", "Qxf7#", "Rad1", "Bb5+", "Kh1", "a8=Q")],
                         ["knight", "pawn", "pawn", "king", "king", "queen", "rook", "bishop", "king", "pawn"])
        self.assertTrue(true_to_move("I will push my pawn because I want cocoa now.", "f6"))
        self.assertFalse(true_to_move("I will push my pawn because I want cocoa now.", "Nf6"))
        self.assertTrue(true_to_move("I am bringing my queen down to warm her feet.", "Qcc3"))
        self.assertFalse(true_to_move("I am sending my little pony over.", "Qc3"))
        self.assertTrue(true_to_move("I am sending my little pony over.", "Nc6"))
        self.assertTrue(true_to_move("I love my pony, and you will see him soon!", "Bb7"), "liking a piece is not moving it")
        self.assertTrue(true_to_move("Your pawns melt away while I stay warm.", "Kb1"))


if __name__ == "__main__":
    unittest.main()
