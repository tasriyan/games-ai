@echo off
setlocal

echo ===============================================
echo   AI-Enhanced Minesweeper Game Uninstaller
echo ===============================================
echo.

set SETUP_DIR=%~dp0
for %%i in ("%SETUP_DIR%\..") do set GAME_DIR=%%~fi
set VENV_DIR=%GAME_DIR%\venv

echo This will remove the AI-Enhanced Minesweeper game and its dependencies.
echo.
echo The following will be removed:
echo   - Virtual environment (venv folder in game directory)
echo   - Desktop shortcut (if it exists)
echo   - Game activator script (setup\play_game.bat)
echo.
echo Game files (main.py, etc.) and setup files will NOT be removed.
echo.

set /p CONFIRM=Are you sure you want to uninstall? (y/n):
if /i not "%CONFIRM%"=="y" (
    echo Uninstallation cancelled.
    pause
    exit /b 0
)

echo.
echo Starting uninstallation...
echo.

:: Remove virtual environment
if exist "%VENV_DIR%" (
    echo Removing virtual environment...
    rmdir /s /q "%VENV_DIR%"
    if exist "%VENV_DIR%" (
        echo WARNING: Could not completely remove virtual environment
        echo You may need to remove it manually: %VENV_DIR%
    ) else (
        echo ✓ Virtual environment removed
    )
) else (
    echo ✓ Virtual environment not found (already removed)
)

:: Remove desktop shortcut
if exist "%USERPROFILE%\Desktop\AI Minesweeper.lnk" (
    echo Removing desktop shortcut...
    del "%USERPROFILE%\Desktop\AI Minesweeper.lnk"
    if exist "%USERPROFILE%\Desktop\AI Minesweeper.lnk" (
        echo WARNING: Could not remove desktop shortcut
    ) else (
        echo ✓ Desktop shortcut removed
    )
) else (
    echo ✓ Desktop shortcut not found (already removed)
)

:: Remove game activator script
if exist "%GAME_DIR%\play_game.bat" (
    echo Removing game activator script...
    del "%GAME_DIR%\play_game.bat"
    if exist "%SETUP_DIR%play_game.bat" (
        echo WARNING: Could not remove game activator script
    ) else (
        echo ✓ Game activator script removed
    )
) else (
    echo ✓ Game activator script not found (already removed)
)

:: Check for other installer-created files
if exist "%SETUP_DIR%install.log" (
    echo Removing installation log...
    del "%SETUP_DIR%install.log"
)

echo.
echo ===============================================
echo   Uninstallation Complete
echo ===============================================
echo.
echo The AI-Enhanced Minesweeper game has been uninstalled.
echo.
echo NOTE: Game source files (main.py, README.md, etc.) were not removed.
echo Setup files in the setup folder were also not removed.
echo If you want to completely remove the game, you can safely delete
echo the entire game folder: %GAME_DIR%
echo.
echo To reinstall the game, run setup\install.bat again.
echo.
pause