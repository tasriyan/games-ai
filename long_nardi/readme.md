# The Pigeon Yard

Long nardi (длинные нарды, long backgammon), flown by pigeons. The board is a yard seen from above at noon: twenty-four tin roofs, your fifteen white pigeons, and a neighbour across the yard with fifteen dark ones. A small AI model running on your own computer plays the neighbour. The rules hang the moves the neighbour may make on a washing line, and the model picks one and says something about it.

![A game against Rashid: four moves hang on the washing line as lettered handkerchiefs, the same letters mark the roofs they land on, and a bird circles while the model chooses](./docs/mid-game.jpg)

## Start it

From the folder that holds both `long_nardi` and `minesweeper`:

```bash
python -m long_nardi.main
```

The game opens in a window of its own (Microsoft Edge or Google Chrome; otherwise a browser tab). Close the window and the game stops.

Nothing needs installing to play: the game uses only what comes with Python. For a model to play the neighbour, [Ollama](https://ollama.com) has to be running on this computer with at least one model pulled (see [The model](#the-model)). Without it the yard's own rules pick the neighbour's moves, and the lines come from the yard's book.

| Option | What it does |
| --- | --- |
| `--port 47620` | The local port. If it is taken, a free one is used. |
| `--no-browser` | Do not open a window. Prints the address and runs until Ctrl+C. |
| `--stay` | Keep running after the window is closed. |
| `--save-dir <folder>` | Where the loft and preferences are kept. Default: `long_nardi/save`. |
| `--ollama <address>` | Where Ollama is listening. Default: `http://127.0.0.1:11434`. |
| `--deadline 4` | Seconds the neighbour waits for the model before the rules choose the move. |
| `--ai-settings <file>` | The AI Minesweeper settings file. Its Ollama model is used when no qwen model is installed and you have not picked one. Default: `minesweeper/save/game.json`. It is only read. |
| `--verbose` | Print debug logging. |

## How a game goes

This is long nardi with nothing in the rules changed. The page has the full table of what each rule looks like in the yard, under **How to play**.

1. **Roll.** Every roll has an old name, called out as the dice stop: six and five is shesh-besh. A double is played four times.
2. **Pick a bird** on a roof whose chimney is lit. Its shadow appears on every roof it can reach.
3. **Click a shadow.** The bird flies down to meet it. Take back undoes a step until the turn is over.

- **The loft.** All fifteen of your birds start on roof 1, and the neighbour's on roof 13. One bird may leave the loft each turn. On your first turn 3-3, 4-4 and 6-6 let out two.
- **Both flocks fly the same way round**, anticlockwise, through all twenty-four roofs.
- **Nobody is hit.** One rival bird on a roof closes it to you.
- **Both dice** must be played when they can be, and the larger one when only one can.
- **No wall of six.** Six roofs in a row are refused while every rival bird is still behind them.
- **Home.** When all fifteen birds are on your last six roofs, they come in to the pigeonholes.
- **Oyn and mars.** Fifteen home first is oyn, one point. If the loser has not brought one bird in, it is mars, two points.

House rules: you always roll first, the wall of six is judged when a turn ends, and scoring stops at mars.

![Mars: all fifteen birds fly a lap over the yard after a win in which the neighbour brought none home](./docs/mars.jpg)

## The neighbours

| Neighbour | At the table | How they play |
| --- | --- | --- |
| Tamar | Blue spotted headscarf, a saucer of pegs | Builds walls and hangs washing on them. The hardest of the three. |
| Rashid | Flat cap, a bicycle against the table, one shoe off | Empties his loft early and runs for home. |
| Professor Ashot | Straw hat, an open book, a bowl of figs | Keeps his birds in the loft as long as he can. The gentlest game. |

The rules work out every legal move and score it. Each neighbour is then offered up to three or four: the strongest one, plus the ones that suit their temper, as long as those are not much worse than the strongest. How much worse they may be is the neighbour's own habit, and **The neighbour's game** in Settings overrides it:

| Setting | What is hung out |
| --- | --- |
| Their own habit | Tamar stays close to the strongest move, Rashid strays further, Ashot furthest. |
| Tight | Only moves very close to the strongest. |
| Loose | Anything that suits the neighbour, however weak. |

For a rough idea of strength, each setting was played 120 times against a stand-in that always made the rules' strongest move, with the neighbour's pick made at random among the moves offered. A real model does not pick at random, so take these as a guide only.

| Neighbour and setting | Games the neighbour won |
| --- | --- |
| Tamar, tight | 47% |
| Tamar, own habit | 40% |
| Rashid, own habit | 39% |
| Professor Ashot, own habit | 33% |
| Tamar, loose | 27% |
| Professor Ashot, loose | 18% |

## The model

The neighbour is played by a model that [Ollama](https://ollama.com) runs on this computer. The game was built and tried with `qwen3:8b`. The yard uses, in this order:

1. the model you picked in Settings, if it is still installed;
2. the first installed model whose name starts with `qwen`;
3. the Ollama model chosen in AI Minesweeper's settings;
4. the first installed chat model.

Each turn the model is told who it is, the roll, how far each side is from home, the lettered moves with a short note on each, and a subject for its line. It answers with a letter and a line. The text beside the handkerchiefs then says who chose the move and who wrote the line.

- **The rules stay in charge.** The model only ever chooses among moves the rules offered. An answer that names anything else is not played.
- **The deadline.** If the model takes longer than 4 seconds, cannot be reached, or does not name one of the moves, the neighbour plays the offered move that suits them best and says a line from the yard's book. With `qwen3:8b` on the computer the game was built on, a turn usually took 1.5 to 2.5 seconds.
- **The lines are checked.** A line that reads the move aloud, uses a number it was not given, claims a win before the game is over, says the wrong side is ahead, is rude, or repeats an earlier line is replaced by one from the yard's book.
- **Answering back.** The box under the board sends the neighbour a message, and they answer in character. It works only with a model.
- **What it is told.** The position, the score between you and that neighbour, and what you type in the box. It is not told your name.

Turn the model off in Settings and the yard's rules pick every move. A small local model writes odd lines now and then; the yard's book is one press away.

## The loft

Every finished game hatches a pigeon, drawn from the record of that game, so no two are alike.

- **Wings.** Twenty-four feathers, one for each roof, as long as the number of times your birds landed there. A dark tip is a roof the neighbour still held at the end.
- **Tail and crest.** The tail is wider the further ahead the winner finished: pale if you won, dark if you lost. Three aqua crest feathers mean a win by mars.
- **Ring and band.** The neck ring is the colour of the neighbour you played. The band carries the roll that opened the game, and the date.
- **Its name.** The yard gives the bird a name at once. With a model on, the model renames it a moment later.

Your fifteen newest birds are your flock in the next game, and picking one up shows its name. The loft also keeps the score against each neighbour.

The loft is kept in `long_nardi/save/loft.json` and your settings in `long_nardi/save/prefs.json`. A game you leave unfinished is kept by the game window itself and comes back, dice and all, the next time you start.

## How it is put together

```
long_nardi/
  main.py                 starts the game
  web/app.py              the local server: serves the page, keeps the loft, carries the model's choice to the page
  web/prefs.py            the settings
  web/static/             the page
    js/engine.js          the rules, every legal turn and its score (pure functions)
    js/table.js           which moves each neighbour is offered, the names of the rolls, what just happened
    js/yard.js            draws the yard, the birds and the loft's pigeons
    js/app.js             the game: your turn, the neighbour's turn, the loft and everything you click
    js/sound.js           the sounds, made in the browser (off until you turn them on)
  yard/lines.py           the three neighbours, every built-in line, and the checks on what a model writes
  yard/voice.py           asks the model for a move and a line, with a deadline, and falls back to the rules
  yard/model.py           talks to Ollama and picks which model to use
  yard/loft.py            the record of finished games, the birds' names and the score
```

The server listens on this computer only (127.0.0.1) and answers only the page it served. The model runs on this computer too, so nothing about your games leaves it.

The page's lettering comes from Google Fonts (Dela Gothic One, Golos Text, Sofia Sans Extra Condensed). Without internet it falls back to fonts already on Windows and everything still works.

World and look: Claude Opus 5.6, as art advisor. Rules, game and the neighbours' lines: Claude Fable 5.2.

## Tests

```bash
python -m unittest discover -s long_nardi/tests -t .
```

```bash
cd long_nardi
node --test "tests/*.test.mjs"
```

The Python tests cover the lines and the checks on them, the model's choice (with a pretend Ollama and clock: slow, wrong, unreachable and switched off), the loft and the local server. The Node tests cover the rules, the moves each neighbour is offered, and the yard's colours. Node is needed only for these tests.
