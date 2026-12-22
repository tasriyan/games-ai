# Games-AI

Classic games reimagined with AI features for a more personal gaming experience.

## What's Here

**[Minesweeper](./minesweeper)** - Minesweeper moved into a haunted hotel at night. Rooms are windows, mines are ghosts and flags are red curtains. An AI companion of your choosing watches from the billboard on the roof and comments on your play, the sky changes with your mood, and beating your best time sets off a party. The original Windows-style window is still included.

[![Minesweeper as a hotel at night: lit rooms with numbers, red curtains, and the companion's remark on the billboard](./minesweeper/docs/hotel-mid-game.jpg)](./minesweeper)

**[Nine Moons](./nine_moons)** - Nine Men's Morris played as the Sun against the Moon. You line up suns to eclipse her moons. She is as sharp as the real moon is full on the night you play, each month's moon is a different opponent with her own temper and remarks, and an almanac keeps the nights you won. Beat her at the full and the date is written in red.

[![Nine Moons: gold suns and silver moons on the board, with the Cold Moon and her remark beside it](./nine_moons/docs/mid-game.jpg)](./nine_moons)

## Requirements

- Windows (local execution)
- Python 3.13
- Microsoft Edge or Google Chrome, for the game windows

## Getting Started

Each game has its own folder with specific setup instructions. Clone the repo and check out individual game READMEs.

```bash
git clone https://github.com/tasriyan/games-ai.git
cd games-ai
```

To play Minesweeper straight away:

```bash
pip install -r minesweeper/requirements.txt
python -m minesweeper.main
```

The companion is optional. Without any AI set up, the game plays as a quiet hotel.

To play Nine Moons:

```bash
python -m nine_moons.main
```

It needs nothing installed. If you have chosen an AI model in Minesweeper's settings, the Moon's remarks are written by that model; otherwise she uses her built-in lines.

## Roadmap

More classic games with AI enhancements coming soon.

## Why AI?

Experimenting with how small AI features can make familiar games feel more engaging and personalized without changing core gameplay.

### License
All the projects in this repository are licensed under the MIT License. See the [LICENSE](./LICENSE) file for details.

---

*Work in progress - feedback welcome!*