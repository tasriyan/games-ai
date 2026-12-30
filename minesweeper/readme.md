# AI Minesweeper: the hotel at night

Minesweeper, moved into a haunted hotel. Every tile is a window: open a room and its light comes on, hang a red curtain on a room you think is haunted, and light every safe room without walking in on a ghost. An AI companion of your choosing watches from the billboard on the roof and has something to say about all of it.

![A game in progress: lit rooms with numbers, red curtains on the haunted ones, and Sherlock Holmes commenting from the billboard on the roof](docs/hotel-mid-game.jpg)

## About This Project

I created this project to learn about programming AI agents for my [Hugging Face Agents course](https://huggingface.co/learn/agents-course), and games are always a fun way to learn new concepts! 

The game began as a nostalgic Windows-style Minesweeper with an AI chat companion. That window is still included (see [The classic window](#the-classic-window)). The hotel is the same game and the same agents behind a new screen.

## How to Play

The rules are Minesweeper's. Only the names have changed:

| In Minesweeper | In the hotel |
|---|---|
| Tile | A window, dark until you open the room |
| Number | How many of the neighbouring rooms hide a ghost |
| Mine | A ghost |
| Flag | A red curtain, hung on a room you think is haunted |
| Mine counter | The pink **GHOSTS** sign: ghosts not yet behind a curtain |
| Timer | The **NIGHT** clock on the roof |
| Best time | The brass **BEST** plaque by the front door |

Open every room that has no ghost and the sun comes up. Open a haunted one and every ghost in the hotel shows itself. The first room you open is never haunted.

### Three sizes

| Size | Rooms | Ghosts |
|---|---|---|
| Inn | 9 × 9 | 10 |
| Hotel | 16 × 16 | 40 |
| Grand | 30 × 16 | 99 |

### Controls

| To | Do this |
|---|---|
| Open a room | Click the window, or press Enter or Space on the selected one |
| Hang or take down a curtain | Right-click, or press F |
| Open a number's neighbours | Click the number once the curtains around it add up to it |
| Move between windows | Arrow keys |
| Start a new game | F2, or the **New game** button |

On a touch screen, switch on **Curtain mode** and a plain tap hangs a curtain.

## Your Companion

Pick who keeps you company in Settings: Oscar Wilde, Sherlock Holmes, Captain Jack Sparrow, Einstein, Shakespeare, Robin Williams, a general friendly AI, or a character you describe yourself.

**It watches you play.** Without being asked, it remarks on:

- your first click, whether it lights up half the hotel or a single room
- a big wave of lights
- a curtain you keep hanging and taking down
- a long pause
- a guess in the dark that comes off
- the last ten rooms, and the chase when a new best time is within reach
- every win and every loss

**It is fair.** It calls a loss avoidable only when a number on the board had already proved the ghost was there. It does not call a win a record unless it is one, and when you miss by a few seconds it says by how much.

**It does not keep you waiting.** If the model takes longer than 2.5 seconds, a built-in line steps in, so the billboard never lags behind the game. Holmes, Wilde and the Captain have built-in lines in their own voices.

**You can talk to it.** Type in the chat box on the right. It is told the state of the game, so you can ask how many rooms are left or what your best time is.

The switch next to the companion's name turns it off. The hotel is then quiet: the billboard shows plain facts and no model is called.

## Record Night

Beat your best time and the hotel throws a party. The clock sign turns gold and reads **RECORD**, the windows spell out your time, the ghosts fly off into the night and there are fireworks.

![Record night: the windows spell out the winning time while the ghosts fly off and fireworks go up](docs/hotel-record-night.jpg)

- Best times are kept for each size. A record has to beat the best time, not equal it, and the first win on a size counts as one.
- When a win is not a record, the plaque shows how far off it was, for example `+5 s`.
- The time is compared with your best in plain Python, so a record never depends on what the model says.
- To see it without earning it, press **Show me a record night** in Settings. It saves nothing.

## The Sky Follows Your Mood

Tell your companion how you feel and the sky changes to suit:

| When you sound | The sky turns to |
|---|---|
| Happy | A golden sunset |
| Sad | Rain |
| Stressed, angry or at peace | Snow |
| Bored | Carnival lights |

You can also pick a sky yourself with the **Sky** buttons.

![The Inn on a rainy night, with Oscar Wilde on the billboard](docs/hotel-inn-rain.jpg)

## Sound and House Rules

- **Sound.** Small effects for lights, curtains, ghosts, wins and records. They are synthesised in the page, so there are no audio files. The **Sound** button turns them off.
- **Click a number to open its neighbours** (on by default). It works once the curtains around the number add up to it. A wrong curtain can cost you the game.
- **First click always opens an area** (off by default). When it is off, only the first room is sure to be safe, as the game has always played, so your times stay comparable with older ones.

Both rules are in Settings.

## Running the Game

From the repository root (the folder that contains `minesweeper`):

```powershell
python -m minesweeper.main
```

The game opens in a window of its own, using Microsoft Edge or Google Chrome in app mode. If neither is installed, it opens as a tab in your default browser. Closing the window stops the game.

| Option | What it does |
|---|---|
| `--classic` | Open the original Tk window instead of the hotel |
| `--port 47613` | Local port for the hotel screen (47613 is the default) |
| `--no-browser` | Do not open a window; print the address and keep running until Ctrl+C |
| `--stay` | Keep running after the game window is closed |
| `--save-dir <folder>` | Use another folder for the save files |
| `--verbose` | Print debug logging |

Starting the game a second time opens another window onto the game that is already running.

The page is served from your own computer (`127.0.0.1`). Nothing leaves it except the calls to the AI provider you chose. With Ollama, or with the companion off, the game needs no internet connection.

### The classic window

```powershell
python -m minesweeper.main --classic
```

The original game is unchanged: a Windows-style board in a Tk window, a chat companion, board colors that change with your mood, and an AI agent that tracks and celebrates your best scores. It shares your player details, AI settings and best times with the hotel.

## AI Features

- **AI Chat Companion**: Chat with an AI companion while playing. Choose from various personas (Einstein, Sherlock Holmes, Oscar Wilde, etc.) or create your own custom persona
- **Mood-Driven Themes**: The AI detects your mood through your chat messages. In the hotel it changes the sky; in the classic window it changes the board colors
- **AI Score Tracking**: An AI agent tracks and celebrates your best scores (though admittedly overkill for this simple task!). The classic window still does it this way. The hotel compares the time with your best in plain Python first, and then asks the companion for the celebration
- **Optional AI**: Turn off all AI features and play the plain game
- **Multiple Providers**: Supports OpenAI, Anthropic Claude, and local Ollama models

### ***Remarks about the features***
While the chat companion that senses your mood and changes game colors accordingly adds genuine twist to the old game, using AI agents for simple score tracking is definitely wasteful overengineering. But hey, it was great practice for building multi-agent applications! 🤖

**Paid providers and the hotel screen**: on the hotel screen the companion speaks up by itself, not only when you write to it. That is roughly one short model call per notable moment (at most one every ten seconds while you play, plus one for each win or loss), and each chat message makes two calls: a tiny one to read your mood and one for the reply. With OpenAI or Anthropic every one of those is billed. With Ollama they are free.

**One more thing**: Every time an LLM runs inference, it consumes resources and pollutes the environment. It's also expensive - you have to pay for the pleasure of chatting with a robot! Please use a local small language model (SLM) with Ollama! There are [plenty of models available](https://ollama.ai/library) that can handle these basic chat tasks and run efficiently on CPU, and playing the game won't cost you dime! Or simply turn the AI off and enjoy the game in its traditional form.

## Installation & Setup

### Prerequisites
- Windows 10/11 (not tested on Mac or Linux)
- Python 3.10 or higher (developed and tested on 3.13)
- Microsoft Edge or Google Chrome for the game window (any modern browser works as a fallback)

### Batch Installer (Recommended)
- installation instructions are [here](setup/installer_readme.md)

### Manual Installation
1. Clone or download this repository
2. Install dependencies:
   ```powershell
   # in powershell:
   
   # Clone the repository
   gh repo clone https://github.com/tasriyan/games-ai games-ai
   cd games-ai/minesweeper

   # Create virtual environment (recommended)
   python -m venv venv
   .\venv\Scripts\Activate.ps1

   # Install dependencies
   pip install -r requirements.txt

   # Run the application (from the repository root, one folder up)
   cd ..
   python -m minesweeper.main
   ```

### AI Configuration
1. Press **Settings**, at the top right of the game
2. Switch **Companion on** and choose your AI provider:
   - **OpenAI**: Requires API key (paid service)
   - **Anthropic**: Requires API key (paid service)  
   - **Ollama**: Free local models (no API key needed)
3. For Ollama:
   - Install [Ollama](https://ollama.ai/) locally
   - Download a model:
     ```powershell
     # in powershell:

     ollama pull llama3.2

     # Verify Ollama is running
     ollama list
     ```
   - The game will connect to your local Ollama server at `http://127.0.0.1:11434`
4. Pick a persona, press **Test connection**, then **Save**

## How It Is Built

- **The screen is a local web page**: plain HTML, CSS and JavaScript, with no framework and no build step. The board, the clock, the sounds and the celebrations all run in the page.
- **A small Python server** from the standard library serves the page on `127.0.0.1` and connects it to the managers and agents the game already had. Each launch gets its own key and requests without it are refused. A stored API key is never sent to the page.
- **The page reports moments, not prose.** For example: "the first click opened 82 rooms", or "ten rooms left and 11 seconds ahead of the best time". Python decides which moments are worth a remark, asks the model, and falls back to a built-in line if the answer is late.
- **The agents are a LangGraph workflow**: a companion agent for remarks and chat, and a scores agent used by the classic window. Your mood is read by a separate, tiny model call, so the reply itself stays in character.
- **No new dependencies.** The hotel runs on the same `requirements.txt` as the classic window.

```
minesweeper/
├── main.py     # launcher: the hotel by default, --classic for the Tk window
├── web/        # the hotel: local server, bridge to the agents, and the page in static/
├── ai/         # LangGraph coordinator, companion agent, scores agent, LLM providers
├── game/       # settings, best times, personas, events
├── ui/         # the classic Tk window
├── setup/      # installer and the list of providers and models (llm.json)
├── docs/       # screenshots
├── tests/      # tests of the local server: python -m unittest discover -s minesweeper/tests -t .
└── save/       # your settings and best times, created on first run
```

### Save files

| File in `save/` | Holds |
|---|---|
| `game.json` | Your name, AI provider, model, API key and persona |
| `scores.json` | Your best time for each size |
| `hotel.json` | Hotel preferences: size, sky, sound and house rules |

The first two are shared with the classic window. The folder is listed in `.gitignore`, because `game.json` can hold an API key.
