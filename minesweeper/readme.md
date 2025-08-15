# AI-Enhanced Minesweeper

A nostalgic Windows-style Minesweeper game with AI-powered features that enhance the classic gameplay experience.

## About This Project

I created this project to learn about programming AI agents for my [Hugging Face Agents course](https://huggingface.co/learn/agents-course), and games are always a fun way to learn new concepts! 

## Features

### Classic Minesweeper
- Traditional minesweeper gameplay with multiple difficulty levels
- Clean, nostalgic Windows-style interface
- Score tracking and leaderboards

### AI Enhancements
- **AI Chat Companion**: Chat with an AI companion while playing. Choose from various personas (Einstein, Sherlock Holmes, Oscar Wilde, etc.) or create your own custom persona
- **Mood-Driven Themes**: The game board colors automatically adapt based on your mood as detected by the AI through your chat messages
- **AI Score Tracking**: An AI agent tracks and celebrates your best scores (though admittedly overkill for this simple task!)

### Flexible AI Usage
- **Optional AI**: Turn off all AI features and play the classic game
- **AI Configuration Required**: Set up your preferred AI provider in settings to enable AI features
- **Multiple Providers**: Supports OpenAI, Anthropic Claude, and local Ollama models

### ***Remarks about the features***
While the chat companion that senses your mood and changes game colors accordingly adds genuine twist to the old game, using AI agents for simple score tracking is definitely wasteful overengineering. But hey, it was great practice for building multi-agent applications! 🤖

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

   # Run the application
   python main.py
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
      - The game will connect to your local Ollama server


4. Test your connection and save settings

## How to Play

1. **Classic Mode**: Just start playing! No AI setup required
2. **AI Mode**: Configure AI in settings, then enjoy:
   - Chat with your AI companion in the chat window
   - Watch the board colors change with your mood
   - Get celebratory messages for new high scores