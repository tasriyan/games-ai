@echo off
setlocal

:: AI-Enhanced Minesweeper Game Activator
:: This script is in the setup folder, game files are in parent folder
set SETUP_DIR=D:\src\ai\games-ai\minesweeper-ai\setup\
for %%i in ("%SETUP_DIR%\..") do set GAME_DIR=%%~fi
set VENV_DIR=%GAME_DIR%\venv

echo ===============================================
echo   AI-Enhanced Minesweeper Game Launcher
echo ===============================================
echo.

:: Check if virtual environment exists
if not exist "%VENV_DIR%\Scripts\activate.bat" (
    echo ERROR: Virtual environment not found
    echo Please run setup\install.bat first
    pause
    exit /b 1
)

:: Check if main.py exists
if not exist "%GAME_DIR%\main.py" (
    echo ERROR: Game files not found
    echo Please make sure main.py is in the game directory
    echo Expected location: %GAME_DIR%\main.py
    pause
    exit /b 1
)

:: Activate virtual environment and run game
echo Activating virtual environment...
call "%VENV_DIR%\Scripts\activate.bat"

echo Starting AI-Enhanced Minesweeper...
echo.
cd /d "%GAME_DIR%"
python main.py

:: Handle any errors
if errorlevel 1 (
    echo.
    echo ERROR: Game crashed or failed to start
    echo Check the console output above for details
    pause
)

:: Deactivate virtual environment
deactivate
