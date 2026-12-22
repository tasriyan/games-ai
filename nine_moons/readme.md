# Nine Moons

Nine Men's Morris, played as the Sun against the Moon. You line up suns to eclipse her moons; she does the same to you. She is as sharp as the real moon is full on the night you play, and each month's moon is a different opponent with her own temper and her own things to say.

![A game under way on the night of 20 December: gold suns and silver moons on the board, the Cold Moon and her remark beside it](./docs/mid-game.jpg)

## Start it

From the folder that holds both `nine_moons` and `minesweeper`:

```bash
python -m nine_moons.main
```

The game opens in a window of its own (Microsoft Edge or Google Chrome; otherwise a browser tab). Close the window and the game stops.

Nothing needs installing to play: the game itself uses only what comes with Python. To have an AI model write her remarks, install AI Minesweeper's requirements and choose a model there (see [Her words](#her-words)).

| Option | What it does |
| --- | --- |
| `--port 47619` | The local port. If it is taken, a free one is used. |
| `--no-browser` | Do not open a window. Prints the address and runs until Ctrl+C. |
| `--stay` | Keep running after the window is closed. |
| `--save-dir <folder>` | Where the almanac and preferences are kept. Default: `nine_moons/save`. |
| `--ai-settings <file>` | The AI Minesweeper settings file to take the model from. Default: `minesweeper/save/game.json`. It is only read. |
| `--verbose` | Print debug logging. |

## How a game goes

1. **Setting out.** You and the Moon take turns putting one piece on any empty point, until all eighteen are on the board. You go first.
2. **Moving.** Then you take turns sliding one piece along a line to the next point, if it is empty.
3. **Alignments.** Three of your suns in a row along a line is an alignment. It eclipses one of her moons: you choose which, and it leaves the board. A moon standing in an alignment of her own is safe, unless all of hers are.

Leave her with two moons, or with no move she can make, and day breaks. If she does it to you first, the night goes on without you.

- **Flying.** A side that is down to three pieces may jump to any empty point. The button under the board turns this off.
- **Twilight.** Fifty moves with no eclipse, or the same position three times, and the game is drawn.
- **Total eclipse.** Beat her on a night when she is full and the almanac writes that date in red.

![Total eclipse: the board at sunrise and a red moon, after a win on a full-moon night](./docs/total-eclipse.jpg)

## How strong she is

Her strength is the real phase of the moon on the night you play, worked out from the date with no internet needed.

| The moon | How she plays |
| --- | --- |
| New | Looks one move ahead and overlooks a good deal. You should win. |
| Crescent to gibbous | Looks two to four moves ahead, with fewer and fewer lapses. |
| Full (four or five nights a month) | Looks five moves ahead and never slips. |

Each month's moon also leans a little in how she plays:

| Month | Moon | Temper |
| --- | --- | --- |
| January | Wolf | hungry; goes straight for your pieces |
| February | Snow | quiet; smothers the board |
| March | Worm | patient; undermines from below |
| April | Pink | sweet-spoken; sets pretty traps |
| May | Flower | generous; lets you build, then prunes |
| June | Strawberry | playful; gambles on long shots |
| July | Buck | proud; charges the centre |
| August | Sturgeon | old and slow; forgets nothing |
| September | Harvest | gathers whatever you leave lying about |
| October | Hunter's | stalks one piece all game |
| November | Beaver | builds walls; hard to break |
| December | Cold | curt and exact; wastes nothing |

## The almanac

Under the board is a calendar of real nights, each with its phase. Tonight is chosen when the game starts; pick any other night to play that moon instead. Every game you finish leaves a mark on its night: gold when you won, silver when she did, violet for twilight, red for a win at the full.

The almanac is kept in `nine_moons/save/almanac.json` and your button choices in `nine_moons/save/prefs.json`. A game you leave unfinished is kept by the game window itself and comes back the next time you start.

## Her words

She remarks on what happens: a line you completed, a gap you left open, a trap of hers, the end of the night. You can answer her in the box under the board.

- **Built-in lines.** Every moon has her own lines for the moments of a game. They need no setup, and they are what you see with no model.
- **An AI model.** If you have chosen a model in AI Minesweeper's settings (OpenAI, Anthropic or Ollama), Nine Moons uses the same one and shows its name on the **Her words** button. Press the button to go back to the built-in lines. The box for answering her works only with a model.

Nine Moons has no settings screen of its own for the model. It reads the provider, model and key from AI Minesweeper's settings file and never changes that file.

The model only writes words. Her moves are plain code and never wait on anything, and plain code also decides what happened (whose mistake it was, whether a trap was real) before anything is said. The model is told that moment, tonight's moon and her temper, and at the start and end of a game the tally of games from your almanac. It is not told your name. If the model takes more than a few seconds, cannot be reached, or says something the board does not bear out, such as blaming you for a mistake you did not make or miscounting the pieces, a built-in line is used instead.

A small local model writes vaguer lines than a large one. If her remarks read oddly, the built-in lines are one press away.

## How it is put together

```
nine_moons/
  main.py                 starts the game
  web/app.py              the local server: serves the page, keeps the almanac, carries her words to the page
  web/prefs.py            the three button choices
  web/static/             the page
    js/morris.js          the rules and her play (pure functions)
    js/sky.js             the phase of the moon for any night, and each month's leanings
    js/moments.js         notices what just happened (a slip, a gift, a trap, an ending)
    js/app.js             the board, the almanac and everything you click
    js/sound.js           the sounds, made in the browser (off until you turn them on)
  moon/sky.py             the same moon sums for the server, and the twelve moons
  moon/lines.py           what each moment means and every built-in line
  moon/voice.py           decides when she speaks and asks the model, with a deadline
  moon/almanac.py         the record of finished games
```

The server listens on this computer only (127.0.0.1) and answers only the page it served.

The page's lettering comes from Google Fonts (Grenze Gotisch, Alegreya Sans, IM Fell English). Without internet it falls back to fonts already on Windows and everything still works.

## Tests

```bash
python -m unittest discover -s nine_moons/tests -t .
```

```bash
cd nine_moons
node --test "tests/*.test.mjs"
```

The Python tests cover the moon sums, the lines, the almanac, her voice (with a pretend model and clock) and the local server. The Node tests cover the rules, her play at every phase and in every month, the moon sums against known new and full moons, and every moment she can remark on. Node is needed only for these tests.
