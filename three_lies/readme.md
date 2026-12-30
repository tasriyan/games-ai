# Three Lies

When the sea goes out you can walk to the house on stilts. The keeper always has somebody upstairs, and never says who. Whatever else you ask him, he is glad to lie about it: four questions, three lies, one card for the door.

It is a game for people who liked wandering about in Myst: pictures you walk into, things to find by looking, and nobody hurrying you except the tide. The keeper speaks through a small AI model running on your own computer. The rules decide which of his answers are lies, and the model that puts them into words isn't told.

![The keeper's room on the first night: a stove, a round table, coats on hooks, a ladder up to a round door with light behind it, and the sea outside the window. Beside it the keeper's words, the four questions and what he answered](./docs/the-room.jpg)

## Start it

From the folder that holds `three_lies`:

```bash
python -m three_lies.main
```

The game opens in a window of its own (Microsoft Edge or Google Chrome; otherwise a browser tab). Close the window and the game stops.

Nothing needs installing to play: the game uses only what comes with Python. For a model to speak for the keeper, [Ollama](https://ollama.com) has to be running on this computer with at least one model pulled (see [The keeper](#the-keeper)). Without it he says lines that were written for him, and every night can be played just the same.

| Option | What it does |
| --- | --- |
| `--port 47640` | The local port. If it is taken, a free one is used. |
| `--no-browser` | Do not open a window. Prints the address and runs until Ctrl+C. |
| `--stay` | Keep running after the window is closed. |
| `--save-dir <folder>` | Where your nights and your settings are kept. Default: `three_lies/save`. |
| `--ollama <address>` | Where Ollama is listening. Default: `http://127.0.0.1:11434`. |
| `--deadline 5` | Seconds the keeper may think before he says a line that was written for him. |
| `--verbose` | Print debug logging. |

## How a night goes

There are three nights so far, each with somebody else upstairs. The same rules hang on the keeper's wall.

1. **Look around.** Touch anything in the room to see it from close by. Looking is free, and he may have something to say about it.
2. **Ask him.** When did your guest come? What colour is their coat? What do they take in their tea? Where did they sit? Each question can be asked once and brings the sea up one step.
3. **Catch him.** If something in the room says otherwise, press **That's a lie** and show him that thing. If you are right he has to put his answer right, and it costs you nothing. If it proves nothing, the sea comes up two steps.
4. **Cross out** what can't be true. Press an hour, a colour, a drink or a seat under the questions, and it is struck from all nine cards. The cards are everybody he ever asks to supper.
5. **Put one card in the door.** The right one opens it. The wrong one ends the night, and you row home.

- **Exactly three of his four answers are lies.** He has picked somebody else for you to suspect, and he answers as if it were that one. Not every lie can be proved, but two always can, and that is enough to be certain.
- **The tide.** At eight steps the sea is over the floor and he stops answering. You can still put in a card.
- **A lost night costs only that night.** Try it again, go on to the next one, or let him show you who it was. When you try again he may have thought of somebody else to blame.
- **You can talk to him.** Type something up the pipe instead of pressing a question. If it is plainly one of the four, it counts as asked. If he isn't sure, he asks back and it costs nothing. Small talk is free and no help at all.
- **Everybody you let out leaves a sliver of light** on the first page, in their own colour.
- **Your evening is kept.** Close the window whenever you like and go on later where you were. Or just close the lid of your laptop: the game waits for you.

Everything can be reached with the Tab key and pressed with Enter, and Escape goes back. **Menu** has the sound (off until you turn it on), the dots on things that can be touched, and a switch that stops the moving sea if the computer has enough to do.

## The keeper

He is played by a model that [Ollama](https://ollama.com) runs on this computer. The game was built with `qwen3:8b`. This is how it and two others did in three evenings, on a laptop with an 8 GB graphics card:

| Model | Lines of its own | Seconds for an answer | Chose one of the safest to blame |
| --- | --- | --- | --- |
| `qwen3:8b` | 58 of 62 | 0.9 | 24 of 24 times |
| `bonsai-2:9b` | 61 of 62 | 1.9 | 24 of 24 times |
| `gemma3:4b` | 54 of 62 | 1.3 | 22 of 24 times |

The remaining lines were ones that had been written for him. The game uses, in this order:

1. the model you picked in the menu, if it is still installed;
2. the first installed model whose name starts with `qwen3`, then `bonsai`, then `gemma`;
3. the first installed chat model.

The model does four things:

- **It picks whom to blame.** While you stand outside, the rules offer three other guests and say how many things in the room would give him away with each. The model chooses one, and every lie of the night follows from that.
- **It says his answers** in its own words, and takes it badly when you catch him.
- **It grumbles** when you touch his things.
- **It answers small talk**, and helps to tell a question from a remark when you type.

What keeps it honest, or rather dishonest in the right places:

- **The part that answers isn't told whether an answer is true.** It gets one answer at a time to put into words, so there is nothing it could give away by accident. Only the line with which he admits a lie knows the right answer, and that line waits until you have proved it.
- **The rules check every line.** An answer has to contain what he was told to say and nothing that could be taken for another answer. A line that names a guest, gives a time or a colour of its own, says whether it is a lie, or repeats an earlier line is not used.
- **The first words are dealt out to it.** Left to itself a small model begins every line the same way and then goes on the same way too. So the game gives it the first words of each sentence, different ones each time, and a line that sounds like one of the last ones, or calls yet another thing dusty, isn't used.
- **The deadline.** If the model takes longer than 5 seconds (7 for small talk), can't be reached, or writes nothing usable in two or three tries, he says a line that was written for him. His dares, his refusals, his welcome and his goodbye are always written ones, because they say how the rules stand.
- **What it is told.** The guest's name goes only into the question whom to blame. Nothing about you is sent, except what you type into the pipe, and the model runs on this computer, so nothing leaves it.

Turn the model off in the menu and he keeps to his written lines.

## How it is put together

```
three_lies/
  main.py                 starts the game
  house/nights.py         the guests, the three nights, what is out of place on each, and every text of the story
  house/rules.py          questions, lies, proofs, the tide and the card; and the check that a night can always be solved
  house/visit.py          what every button does, and what the page may know
  house/keeper.py         asks the model beforehand for what he will need, with a deadline, and falls back to the written lines
  house/lines.py          the written lines, and the checks on what a model writes
  house/ears.py           sorts what you type
  house/model.py          talks to Ollama and picks which model to use
  house/book.py           your nights, kept in a file
  web/app.py              the local server: serves the page and carries out what is pressed on it
  web/prefs.py            the settings
  web/static/             the page
    game.js               draws the room, the questions, the cards and the story
    things.js             where everything in the room is on its picture
    window.js             the sea and the sky outside, drawn live behind the window panes
    sound.js              the sea, the weather, the stove, the clock and the cat, made on the spot
    pictures/             the painted pictures
  art/                    where the pictures come from
```

The server listens on this computer only (127.0.0.1) and answers only the page it served.

Your nights are kept in `three_lies/save/visits.json` and your settings in `three_lies/save/prefs.json`.

The page's lettering comes from Google Fonts (Hanken Grotesk, La Belle Aurore, Marcellus, Old Standard TT, Pinyon Script). Without internet it falls back to fonts already on the computer and everything still works.

Look, story, rules, game and the keeper's written lines: Claude Opus 5.6.

### The pictures

No picture generator was used. The house, the room and everything in it are written down as shapes in `art/`, and a small program in a web page follows the light through them until the picture is finished. The window panes are left open in the pictures of the room, so that the game can put the moving sea behind them.

To draw them again after a change you need a graphics card, NumPy and Pillow, and a little over an hour. First write the lists of pictures, then start the server that keeps the light:

```bash
python three_lies/art/jobs.py --chain all.json
```

```bash
python three_lies/art/serve.py --out <folder for the light>
```

Open the address that `jobs.py` printed and wait until the page says that it is done. Then turn the light into pictures:

```bash
python three_lies/art/develop.py <folder for the light>
```

## Tests

```bash
python -m unittest discover -s three_lies/tests -t .
```

```bash
cd three_lies
node --test "tests/*.test.mjs"
```

The Python tests play every night against everybody he could blame and check that a careful visitor always ends up certain. They also cover the lines and the checks on them, the keeper (with a pretend Ollama and clock: slow, wrong, unreachable and switched off), what the page is told and when, what is kept, and the local server. The Node tests check that every picture is there, that everything that can be touched is where the picture shows it, and that the sea outside is drawn as sharply as the graphics card has time for. Node is needed only for these tests.
