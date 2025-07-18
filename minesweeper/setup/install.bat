@echo off
setlocal enabledelayedexpansion

echo ===============================================
echo   AI-Enhanced Minesweeper Game Installer
echo ===============================================
echo.

:: Check if Python is installed
echo [1/6] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

:: Get Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Python %PYTHON_VERSION% found!

:: Check Python version (basic check for 3.x)
echo %PYTHON_VERSION% | findstr /r "^3\." >nul
if errorlevel 1 (
    echo ERROR: Python 3.8+ is required, but found %PYTHON_VERSION%
    pause
    exit /b 1
)

:: Set installation directory (parent of setup folder)
set SETUP_DIR=%~dp0
for %%i in ("%SETUP_DIR%\..") do set GAME_DIR=%%~fi
set VENV_DIR=%GAME_DIR%\venv

echo.
echo [2/6] Setting up virtual environment...
echo Game directory: %GAME_DIR%
echo Setup directory: %SETUP_DIR%

:: Create virtual environment
if exist "%VENV_DIR%" (
    echo Virtual environment already exists, removing old one...
    rmdir /s /q "%VENV_DIR%"
)

python -m venv "%VENV_DIR%"
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo Virtual environment created successfully!

:: Activate virtual environment
echo.
echo [3/6] Activating virtual environment...
call "%VENV_DIR%\Scripts\activate.bat"
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

:: Upgrade pip
echo.
echo [4/6] Upgrading pip...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo WARNING: Failed to upgrade pip, continuing anyway...
)

:: Install dependencies
echo.
echo [5/6] Installing game dependencies...
if exist "%GAME_DIR%\requirements.txt" (
    pip install -r "%GAME_DIR%\requirements.txt"
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        echo Please check requirements.txt file
        pause
        exit /b 1
    )
    echo Dependencies installed successfully!
) else (
    echo WARNING: requirements.txt not found
    echo Installing basic dependencies...
    pip install requests
)

:: Create activator script
echo.
echo [6/6] Creating game activator...
(
echo @echo off
echo setlocal
echo.
echo :: AI-Enhanced Minesweeper Game Activator
echo :: This script is in the setup folder, game files are in parent folder
echo set SETUP_DIR=%~dp0
echo for %%%%i in ^("%%SETUP_DIR%%\.."^) do set GAME_DIR=%%%%~fi
echo set VENV_DIR=%%GAME_DIR%%\venv
echo.
echo echo ===============================================
echo echo   AI-Enhanced Minesweeper Game Launcher
echo echo ===============================================
echo echo.
echo.
echo :: Check if virtual environment exists
echo if not exist "%%VENV_DIR%%\Scripts\activate.bat" ^(
echo     echo ERROR: Virtual environment not found!
echo     echo Please run setup\install.bat first
echo     pause
echo     exit /b 1
echo ^)
echo.
echo :: Check if main.py exists
echo if not exist "%%GAME_DIR%%\main.py" ^(
echo     echo ERROR: Game files not found!
echo     echo Please make sure main.py is in the game directory
echo     echo Expected location: %%GAME_DIR%%\main.py
echo     pause
echo     exit /b 1
echo ^)
echo.
echo :: Activate virtual environment and run game
echo echo Activating virtual environment...
echo call "%%VENV_DIR%%\Scripts\activate.bat"
echo.
echo echo Starting AI-Enhanced Minesweeper...
echo echo.
echo cd /d "%%GAME_DIR%%"
echo cd ..
echo echo.
echo python -m minesweeper.main
echo.
echo :: Handle any errors
echo if errorlevel 1 ^(
echo     echo.
echo     echo ERROR: Game crashed or failed to start
echo     echo Check the console output above for details
echo     pause
echo ^)
echo.
echo :: Deactivate virtual environment
echo deactivate
) > "%GAME_DIR%\play_game.bat"

:: Create desktop shortcut (optional)
echo.
echo Would you like to create a desktop shortcut? (y/n)
set /p CREATE_SHORTCUT=
if /i "%CREATE_SHORTCUT%"=="y" (
    echo Creating desktop shortcut...
    
    :: Check for custom icon
    set ICON_PATH=%SETUP_DIR%minesweeper_icon.ico
    if not exist "!ICON_PATH!" (
        set ICON_PATH=%SETUP_DIR%minesweeper_icon.svg
    )
    if not exist "!ICON_PATH!" (
        set ICON_PATH=%SETUP_DIR%play_game.bat,0
        echo Note: Using default icon. For custom icon, add minesweeper_icon.ico to setup folder
    ) else (
        echo Using custom game icon: !ICON_PATH!
    )
    
    :: Create the shortcut
    powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\AI Minesweeper.lnk'); $Shortcut.TargetPath = '%GAME_DIR%\play_game.bat'; $Shortcut.WorkingDirectory = '%GAME_DIR%'; $Shortcut.IconLocation = '!ICON_PATH!'; $Shortcut.Description = 'AI-Enhanced Minesweeper Game - Classic gameplay with AI companion'; $Shortcut.Save()"
    
    if errorlevel 1 (
        echo WARNING: Could not create desktop shortcut
    ) else (
        echo Desktop shortcut created successfully!
    )
)

:: Installation complete
echo.
echo ===============================================
echo   Installation Complete!
echo ===============================================
echo.
echo The AI-Enhanced Minesweeper game has been installed successfully!
echo.
echo To play the game:
echo   1. Double-click "play_game.bat"
if /i "%CREATE_SHORTCUT%"=="y" (
    echo   2. Or use the desktop shortcut "AI Minesweeper"
)
echo.
echo To configure AI features:
echo   - Run the game and go to Settings ^> Game Settings
echo   - Choose your AI provider (OpenAI, Anthropic, or Ollama)
echo   - For Ollama (free local AI), install from https://ollama.ai
echo.
echo Custom Icon:
if exist "%SETUP_DIR%minesweeper_icon.ico" (
    echo   ✓ Custom icon applied to shortcut
) else (
    echo   ℹ Add minesweeper_icon.ico to setup folder for custom icon
)
echo.
echo Environmental Note:
echo   Consider using local AI (Ollama) to reduce environmental impact!
echo.
echo Enjoy your game!
echo.
pause