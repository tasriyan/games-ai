# AI-Enhanced Minesweeper

A nostalgic Windows-style Minesweeper game with AI-powered features that enhance the classic gameplay experience.

## About This Project

I created this project to learn about programming AI agents for my [Hugging Face Agents course](https://huggingface.co/learn/agents-course), and games are always a fun way to learn new concepts! 

## The hotel at night (the new screen)

The game now opens as a hotel at night. Every tile is a window: open a room and its light comes on, hang a red curtain on a room you think is haunted, and try not to walk in on a ghost.

- **Your companion watches you play.** It speaks from the billboard on the roof: about a lucky first click, a big wave of lights, a curtain you keep moving, a long pause, the last few rooms, and every win and loss. It is fair about it: it only calls a loss avoidable when a number on the board had already proved the ghost was there.
- **Record night.** Beat your best time and the hotel throws a party: the clock sign turns gold, the windows spell out your time, the ghosts fly off and there are fireworks. Settings has a "Show me a record night" button if you want to see it without earning it.
- **The sky follows your mood.** Tell your companion how you feel and the sky changes: golden sunset, snow, rain, carnival. You can also pick a sky yourself.
- **Sound.** Small synthesised effects, no audio files. The Sound button turns them off.
- **House rules** (in Settings): click a number to open its neighbours once the curtains around it add up (on by default), and "first click always opens an area" (off by default, so times stay comparable with your old ones).
- **Keyboard.** Arrow keys move between windows, Enter or Space opens, F hangs a curtain, F2 starts a new game.

The screen is a local web page shown in a window of its own (Microsoft Edge or Chrome in app mode). Nothing leaves your computer except the calls to the AI provider you chose. It needs no internet connection when you use Ollama.

The game logic for the companion is still Python: the LangGraph coordinator, the personas, the providers and the save files are the same ones as before.

```powershell
# from the repository root (the folder that contains "minesweeper")
python -m minesweeper.main             # the hotel
python -m minesweeper.main --classic   # the original Tk window, unchanged
```

Other options: `--port 47613` (local port), `--no-browser` (print the address and do not open a window), `--stay` (keep running after the window is closed), `--save-dir <folder>` (use another folder for the save files), `--verbose`.

Closing the game window stops the game. Hotel-only preferences (sound, house rules, size, sky) are kept in `save/hotel.json`; player, AI settings and best times stay in `save/game.json` and `save/scores.json`, shared with the classic window.

## Features

### Classic Minesweeper
- Traditional minesweeper gameplay with multiple difficulty levels
- Clean, nostalgic Windows-style interface (`--classic`)
- Score tracking and leaderboards

### AI Enhancements
- **AI Chat Companion**: Chat with an AI companion while playing. Choose from various personas (Einstein, Sherlock Holmes, Oscar Wilde, etc.) or create your own custom persona
- **Mood-Driven Themes**: The game board colors automatically adapt based on your mood as detected by the AI through your chat messages
- **AI Score Tracking**: An AI agent tracks and celebrates your best scores (though admittedly overkill for this simple task!). The classic window still does it this way. The hotel screen compares the time with your best in plain Python first, so a record never depends on the model, and then asks the companion for the celebration.

### Flexible AI Usage
- **Optional AI**: Turn off all AI features and play the classic game
- **AI Configuration Required**: Set up your preferred AI provider in settings to enable AI features
- **Multiple Providers**: Supports OpenAI, Anthropic Claude, and local Ollama models

### ***Remarks about the features***
While the chat companion that senses your mood and changes game colors accordingly adds genuine twist to the old game, using AI agents for simple score tracking is definitely wasteful overengineering. But hey, it was great practice for building multi-agent applications! 🤖

**Paid providers and the hotel screen**: on the hotel screen the companion speaks up by itself, not only when you write to it. That is roughly one short model call per notable moment (at most one every ten seconds while you play, plus one for each win or loss), and each chat message makes two calls: a tiny one to read your mood and one for the reply. With OpenAI or Anthropic every one of those is billed. With Ollama they are free.

**One more thing**: Every time an LLM runs inference, it consumes resources and pollutes the environment. It's also expensive - you have to pay for the pleasure of chatting with a robot! Please use a local small language model (SLM) with Ollama! There are [plenty of models available](https://ollama.ai/library) that can handle these basic chat tasks and run efficiently on CPU, and playing the game won't cost you dime! Or simply turn the AI off and enjoy the game in its traditional form.

## Installation & Setup

### Prerequisites
- Windows 10/11 (not tested on Mac or Linux)
- Python 3.8 or higher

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
1. Open Settings from the game menu
2. Choose your AI provider:
   - **OpenAI**: Requires API key (paid service)
   - **Anthropic**: Requires API key (paid service)  
   - **Ollama**: Free local models (no API key needed)
   3. For Ollama:
      - Install [Ollama](https://ollama.ai/) locally
      - Download a model:
      ``` powershell 
       # in powershell:

       ollama pull llama3.2
   
       # Verify Ollama is running
       ollama list
      ```
      - The game will connect to your local Ollama server at `http://127.0.0.1:11434`


4. Test your connection and save settings

## How to Play

1. **Without AI**: Just start playing! No AI setup required. Switch the companion off and the hotel is quiet.
2. **AI Mode**: Configure AI in settings, then enjoy:
   - Chat with your AI companion in the chat window
   - Hear what it thinks of your play, from the billboard on the roof
   - Watch the sky (or, in the classic window, the board colors) change with your mood
   - Get a proper celebration for new best times