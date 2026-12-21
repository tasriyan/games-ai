# AI-Enhanced Minesweeper - Installation Package

This package contains everything you need to install and run the AI-Enhanced Minesweeper game on Windows.

## 📦 Package Contents

| File                              | Description                                                      | Location |
|-----------------------------------|------------------------------------------------------------------|----------|
| `setup/install.bat`               | **Windows Batch Installer** - Main installation script           | Setup folder |
| `setup/llm.json`                  | **LLM providers config** - add/remove an llm model or a provider | Setup folder |
| `play_game.bat`                   | **Game Activator** - Created by installer to launch the game     | Setup folder |
| `setup/uninstall.bat`             | **Uninstaller** - Removes the game and its dependencies          | Setup folder |
| `requirements.txt`                | **Dependencies List** - Python packages needed for the game      | Game folder |
| `main.py`                         | **Game Entry Point** - The main game file                        | Game folder |
| `README.md`                       | **Game Documentation** - Information about the game              | Game folder |

## 🚀 Quick Start

### Batch Installer
1. **Navigate to the setup folder**
2. **Double-click `install.bat`**
3. **Follow the prompts**
4. **Double-click `play_game.bat` to start playing**

## 📋 Prerequisites

- **Windows 10/11** (not tested on Mac or Linux)
- **Python 3.10 or higher** installed and in PATH (developed and tested on 3.13)
- **Microsoft Edge or Google Chrome** for the game window (any modern browser works as a fallback)
- **Internet connection** for downloading dependencies

### Installing Python (if needed)
1. Go to [python.org](https://python.org)
2. Download Python 3.10 or higher
3. **Important:** Check "Add Python to PATH" during installation
4. Verify by opening Command Prompt and typing: `python --version`

## 🎮 Installation Process

The installer will:
1. ✅ **Check Python installation** and version
2. ✅ **Create a virtual environment** (isolated Python environment)
3. ✅ **Install game dependencies** from requirements.txt
4. ✅ **Create game activator script** (play_game.bat)
5. ✅ **Optionally create desktop shortcut**

## 🎯 Running the Game

After installation, you can start the game by:
- **Double-clicking `play_game.bat`** in the game folder
- **Using the desktop shortcut** (if created)
- **Running:** `python -m minesweeper.main` (from the `games-ai` folder, one level above the game directory, after activating virtual environment)

The game opens as a hotel at night, in a window of its own. To open the original Windows-style window instead, run `python -m minesweeper.main --classic`. The [game documentation](../readme.md) describes both.

## 🤖 AI Configuration

The game supports multiple AI providers (`setup/llm.json` file lists the providers with their models):

### Free Option: Ollama (Recommended)
1. Install [Ollama](https://ollama.ai/) locally
2. Download a model: `ollama pull llama3.2`
3. Configure in game settings

### Paid Options:
- **OpenAI:** Requires API key
- **Anthropic:** Requires API key

### No AI Option:
- Switch the companion off in settings for plain minesweeper

## 🛠️ Troubleshooting

### Common Issues:

**"Python is not installed or not in PATH"**
- Install Python from python.org
- Make sure "Add Python to PATH" was checked during installation

**"Virtual environment not found"**
- Run `setup/install.bat` again
- Make sure antivirus isn't blocking the installation

**"Game files not found"**
- Make sure `main.py` is in the main game directory (not in setup folder)
- Re-download the game files

**"Dependencies installation failed"**
- Check your internet connection
- Try running `setup/install.bat` as administrator
- Temporarily disable antivirus during installation

**AI features not working**
- AI features are optional - the game works without them
- Check your API keys in settings
- Try using Ollama for free local AI

## 🗑️ Uninstalling

To remove the game:
1. **Run `setup/uninstall.bat`**
2. **Or manually delete:**
   - `venv` folder (virtual environment in game directory)
   - `play_game.bat` (game activator)
   - Desktop shortcut (if created)

**Note:** Game source files (main.py, README.md, etc.) and setup files are not removed by the uninstaller.

## 📁 Directory Structure

After installation, your game folder will look like:
```
games-ai
├──minesweeper/
   ├── main.py                         # Game entry point
   ├── requirements.txt                # Dependencies
   ├── README.md                       # Game documentation
   ├── venv/                           # Virtual environment (created by installer)
   ├── setup/                          # Setup folder
   │   ├── install.bat                 # Batch installer
   │   ├── minesweeper_icon.ico        # Shortcut icon
   │   ├── play_game.bat               # Game launcher (created by installer)
   │   ├── uninstall.bat               # Uninstaller
   │   └── llm.json                    # setup file for all your llm providers
   ├── save/                           # player profile and saved scores
   │   ├── game.json                   # player game settings
   │   ├── scores.json                 # game scores
   │   └── hotel.json                  # hotel screen preferences
   └── [other game files]              # UI, AI, and business logic files
```

## 🔧 Advanced Usage

### Manual Installation
If the installers don't work, you can install manually from the game directory:
```bash
# Navigate to the game directory (not the setup folder)
cd games-ai/minesweeper

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the game (from the games-ai folder, one level up)
cd ..
python -m minesweeper.main
```

### Development Mode
For developers who want to modify the game:
```bash
# Install in development mode
pip install -e .

# Or install additional dev dependencies
pip install -r requirements-dev.txt  # if available
```

## 🌍 Environmental Note

**Environmental Impact**: Every time an LLM runs, it consumes resources and pollutes the environment. Please use a local small language model (SLM) with [Ollama](https://ollama.ai/library)! There are plenty of models available that can handle these basic chat tasks and run efficiently on CPU. Or simply turn the AI off and enjoy the game in its traditional form.

---