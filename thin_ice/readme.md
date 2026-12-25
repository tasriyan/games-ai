# Thin Ice

Chess on a frozen pond, for players who keep losing pieces without seeing why. You play the red coats from the near bank. The pond shows you one true thing about the position, worked out by the rules: which pieces can be taken, right now, for nothing. The ice cracks under them. A small AI model running on your own computer plays the navy coats: the rules write the moves it may make on a slate, and the model picks one and says something across the water.

![A game against Greta: her three moves on the slate with the chosen one lit, a red knight picked up, solid yellow marks on its safe squares and a cracked square where it would be taken](./docs/mid-game.jpg)

## Start it

From the folder that holds `thin_ice`:

```bash
python -m thin_ice.main
```

The game opens in a window of its own (Microsoft Edge or Google Chrome; otherwise a browser tab). Close the window and the game stops.

Nothing needs installing to play: the game uses only what comes with Python. For a model to play the navy coats, [Ollama](https://ollama.com) has to be running on this computer with at least one model pulled (see [The model](#the-model)). Without it the pond's own rules pick the opponent's moves, and the lines come from the bank's own book.

| Option | What it does |
| --- | --- |
| `--port 47630` | The local port. If it is taken, a free one is used. |
| `--no-browser` | Do not open a window. Prints the address and runs until Ctrl+C. |
| `--stay` | Keep running after the window is closed. |
| `--save-dir <folder>` | Where the album, the count of the model's choices and your settings are kept. Default: `thin_ice/save`. |
| `--ollama <address>` | Where Ollama is listening. Default: `http://127.0.0.1:11434`. |
| `--deadline 5` | Seconds the opponent waits for the model before the pond's own rules choose the move. |
| `--verbose` | Print debug logging. |

## How a game goes

This is chess with nothing in the rules changed. The page has the full rules in the pond's words, and a table of who is who, under **Reading the ice**.

1. **Pick up one of your figures.** Every square it can go to is marked: solid yellow is a safe landing, hollow yellow on cracks is a square where you would lose it.
2. **Point at a square** and the whole pond shows what would be cracked after the move. The line under the pond says the same in words, with the real chess names: "Knight to f5. Thin ice: their knight on e7 can take it."
3. **Press the square.** The opponent's slate goes up, one move lights, and they answer.

With the keyboard, the arrow keys walk the pond, Enter picks up and puts down, and Escape puts a figure back.

- **Cracks under a piece** mean the other side can take it and come out at least a pawn ahead, counting every piece that could join the swap. Short cracks are about a pawn. Long cracks with dark water are a piece or more. A guarded piece that can only be swapped evenly stands on sound ice.
- **Their ice cracks too.** A crack under a navy coat is something you can win.
- **Read the ice** has three settings: both sides, mine only, or off. Turn it down when you find you have already seen the crack before it is drawn.
- **What the ice cannot see.** It shows what can be taken right now. It does not look two moves ahead, so forks, pins and checkmates are still yours to find.
- **Take back** as often as you like until the game is over. It takes back your move and their answer.
- **Give up** counts as a loss. Nils and Greta give up too, when they are hopelessly behind two turns running; the Ferryman never does.
- **Your game is kept.** Close the window in the middle of a game and it is waiting when you come back.

## The three across the pond

| Opponent | On the bank | How they play |
| --- | --- | --- |
| Nils | Bobble hat, striped scarf, a mug of cocoa | Nine years old. Takes whatever he can reach and forgets what he left behind. The gentlest game. |
| Greta | Spotted headscarf, a tea urn that never runs dry | Brings everyone out, keeps them guarded and puts her king away early. She will not hand you pieces. |
| The Ferryman | Peaked cap, a beard, an oar he will not put down | Out of work until the thaw. Goes straight across the water at your king. The hardest of the three. |

The rules work out every legal move and score it. An opponent is then offered up to four of them on the slate: usually the strongest, plus the ones that suit their temper, as long as those are not much worse than the strongest. The model chooses among those and nothing else, so how strong an opponent is comes from what is written on the slate:

- how far ahead the rules look when they score the moves (Nils and Greta one move, the Ferryman two or three);
- how much worse than the strongest a move may be and still be offered;
- how often the strongest move is on the slate at all (for Nils, half the time);
- what the model is told about a move. Nils is told only what it does. Greta is also told when a piece can be taken where it lands. The Ferryman is told which move is soundest and what the others give up.

Greta, and Nils at his two sharper levels, are never offered a move that lets you give checkmate on the spot. The gentler Nils walks into one happily.

### A level that follows you

Each opponent has five levels: gentlest, gentler, their own game, sharper, sharpest. Lose twice running to one of them and they play a notch gentler from the next game. Win twice running and they play a notch sharper. A draw starts the count again. **Settings** shows where each of them stands, in plain words, with buttons to move a level yourself and one to keep the levels where they are.

To set the levels, each one was played 100 times (the Ferryman 40) against two stand-in players, with the opponent choosing the strongest move on the slate as often as the model was measured to. Both stand-ins move almost at random unless something is on thin ice. The beginner takes a piece on thin ice three times in four and steps off thin ice a little more than half the time. The careful one reads the ice nearly every time and mostly looks at what a move leaves behind. Neither plans, and real people are not like either, so take these as a guide only.

| Opponent and level | Games the beginner stand-in won | Games the careful stand-in won |
| --- | --- | --- |
| Nils, gentlest | 94% | 99% |
| Nils, gentler | 91% | 97% |
| Nils, his own game | 69% | 96% |
| Nils, sharper | 43% | 89% |
| Nils, sharpest | 27% | 72% |
| Greta, gentlest | 21% | 74% |
| Greta, gentler | 17% | 62% |
| Greta, her own game | 5% | 34% |
| Greta, sharper | 5% | 26% |
| Greta, sharpest | 0% | 4% |
| The Ferryman, any level | not played | 0% to 3% |

The Ferryman is there for the day the other two stop being a contest. `node tests/tune.mjs` plays these games again after a change.

## The model

The navy coats are played by a model that [Ollama](https://ollama.com) runs on this computer. The game was built and tried with `bonsai-2:9b`. The pond uses, in this order:

1. the model you picked in Settings, if it is still installed;
2. the first installed model whose name starts with `bonsai`, then `gemma`, then `qwen`;
3. the first installed chat model.

Each turn the model is told who it is, the move number, who has more left on the ice, what your last move did to it, the lettered moves with a short note on each, and a subject for its line. It answers with a letter and a line. The text under the slate then says who chose the move and who wrote the line.

- **The rules stay in charge.** The model only ever chooses among moves the rules offered. An answer that names anything else is not played.
- **The deadline.** If the model takes longer than 5 seconds, cannot be reached, or does not name one of the moves, the opponent plays the offered move that suits them best and says a line from the bank's own book.
- **The lines are checked.** A line that names a square or a move, uses a number, announces a check, a capture or a win that did not happen, names the wrong piece, says the wrong side is ahead, is rude, or repeats an earlier line is replaced by one from the bank's own book. A move that takes, checks or mates always gets the book's remark for it.
- **Calling across the pond.** The box under the pond sends the opponent a message, and they answer in character. It works only with a model.
- **What it is told.** The position as the notes above describe it, the score between you and that opponent, and what you type in the box. It is not told your name.

Measured on the computer the game was built on, over 84 turns from simulated games: `bonsai-2:9b` named a move on the slate on all but one, in 2.3 seconds on average and never more than 3.1. When the strongest move was on the slate it chose it half the time as Nils, four times in ten as Greta, and every time as the Ferryman, who is told which one it is. About two in three of its lines passed the checks. Settings keeps the same count for your own computer as you play.

Turn the model off in Settings and the pond's rules pick every move. A small local model writes odd lines now and then; the bank's own book is one press away.

## What you keep

![The end of a lost game: the red king in open water, every piece's trail left on the ice, and the three moves that cost the most](./docs/where-it-cracked.jpg)

- **Where it cracked.** When a game ends, the pond looks back over it two moves deep and picks out up to three moves that cost their mover the most, yours or theirs. The rules write a sentence for each: what was played, and what it left on thin ice. Press one to see the pond as it stood.
- **The album.** Each figure leaves its own kind of mark as it moves, so the ice slowly fills with a drawing of the game. A finished game of three moves or more is kept as that drawing, red lines yours and navy theirs, with the date, the opponent and how it ended.
- **Its name.** The pond gives a game a name at once. With a model on, the model renames it a moment later.
- **The score** against each opponent, and the level each is playing at.

The album is kept in `thin_ice/save/album.json`, your settings in `thin_ice/save/prefs.json`, and the count of the model's choices in `thin_ice/save/choices.json`. A game you leave unfinished is kept by the game window itself.

## How it is put together

```
thin_ice/
  main.py                 starts the game
  web/app.py              the local server: serves the page, keeps the album, carries the model's choice to the page
  web/prefs.py            the settings
  web/static/             the page
    js/engine.js          the rules of chess, every legal move and its score (pure functions)
    js/ice.js             thin ice: what can be taken for nothing, the sentences that say so, and the look back
    js/bank.js            which moves each opponent is offered at each level, and when they give up
    js/pond.js            draws the pond, the figures, their trails, the cracks and the portraits
    js/app.js             the game: your turn, their turn, the end of a game, the album and everything you click
  bank/lines.py           the three opponents, every built-in line, and the checks on what a model writes
  bank/voice.py           asks the model for a move and a line, with a deadline, and falls back to the rules
  bank/model.py           talks to Ollama and picks which model to use
  bank/album.py           finished games, their names, the score, the level that follows it, the count of choices
  tests/tune.mjs          plays whole games against the stand-in players, to set the levels
```

The server listens on this computer only (127.0.0.1) and answers only the page it served. The model runs on this computer too, so nothing about your games leaves it.

The page's lettering comes from Google Fonts (Bagel Fat One, Poiret One, Familjen Grotesk). Without internet it falls back to fonts already on Windows and everything still works.

Look, rules, game and the opponents' lines: Claude Fable 5.2.

## Tests

```bash
python -m unittest discover -s thin_ice/tests -t .
```

```bash
cd thin_ice
node --test "tests/*.test.mjs"
```

The Node tests check the rules against the move counts every chess program is checked against, then thin ice and its sentences, the slates at every level, and the drawing. The Python tests cover the lines and the checks on them, the model's choice (with a pretend Ollama and clock: slow, wrong, unreachable and switched off), the album and its levels, and the local server. Node is needed only for these tests and for `tests/tune.mjs`.
