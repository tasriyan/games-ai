# Installers

<img src="icons/games-ai.png" width="128" alt="The Games-AI icon: a pigeon crossing the full moon over a small hotel, with a red figure on cracked ice">

One installer for each system puts all four games on a computer: Minesweeper, Nine Moons, The Pigeon Yard and Thin Ice. Python and the AI libraries are inside, so nothing else has to be installed. The games open in Microsoft Edge or Google Chrome if there is one, otherwise in the default browser.

## Installing

| System | File | How |
|---|---|---|
| Windows 10 or 11 | `Games-AI-<version>-windows-x64-setup.exe` | Double-click it. No administrator needed. The games go in the Start menu, and on the desktop if you tick that. |
| macOS, Apple chip | `Games-AI-<version>-macos-arm64.pkg` | Double-click it. The games go in Applications, in the Games-AI folder. |
| macOS, Intel chip | `Games-AI-<version>-macos-x64.pkg` | The same. |
| Linux, 64-bit PC | `Games-AI-<version>-linux-x64.run` | `sh Games-AI-<version>-linux-x64.run`. No root needed. The games go in the applications menu. |

The installers are not signed, so Windows and macOS warn about them the first time:

- **Windows** says "Windows protected your PC". Choose **More info**, then **Run anyway**.
- **macOS** refuses to open the file. Open **System Settings > Privacy & Security**, scroll down and choose **Open Anyway**.

Installing a newer version over an older one keeps your saves.

## Saves

| System | Folder |
|---|---|
| Windows | `%APPDATA%\Games-AI` |
| macOS | `~/Library/Application Support/Games-AI` |
| Linux | `~/.local/share/games-ai` |

Each game has its own folder there, with a `game.log` that says what happened if a game does not start. Minesweeper's folder also holds an AI key if you entered one. Games run from the source code keep using their own `save` folders; to bring those saves along, copy the files from `<game>/save` into the matching folder above.

## Removing

- **Windows**: Settings > Apps > Games-AI > Uninstall.
- **macOS**: move the Games-AI folder from Applications to the Trash.
- **Linux**: `sh ~/.local/opt/games-ai/uninstall.sh`

Saves are kept. Delete the folder above to remove them too.

## Building

An installer is built on the system it is for, with Python 3.13 (and [NSIS](https://nsis.sourceforge.io) on Windows):

```bash
python -m pip install -r installer/requirements.txt
python installer/build.py --version 1.0.0
```

The installer appears in `installer/dist`. Use a fresh virtual environment, so that nothing else you have installed gets packed. A Linux build runs on systems at least as new as the one it was built on.

[The Installers workflow](../.github/workflows/installers.yml) builds all of them on GitHub, installs each one and checks that the games start. Run it from the Actions tab to try a build. Push a tag such as `v1.0.0` to publish the installers on the Releases page.

| File | What it does |
|---|---|
| `build.py` | Builds the installer for this system |
| `games.py` | The list of games. A new game is added here, and to `windows/setup.nsi` |
| `games.spec` | What PyInstaller packs |
| `launcher.py` | Starts an installed game with its saves in the player's own folder |
| `ai_check.py` | Checks that a build can load its AI libraries |
| `smoke.py` | Checks that installed games start: `python installer/smoke.py <folder with the games>` |
| `windows/`, `linux/` | The setup scripts |
| `icons/` | The icons. `games-ai.svg` is the source of the installer's own |
