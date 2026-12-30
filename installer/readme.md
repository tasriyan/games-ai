# Installers

<img src="icons/games-ai.png" width="128" alt="The Games-AI icon: a pigeon crossing the full moon over a small hotel, with a red figure on cracked ice">

One installer for each system puts all five games on a computer: Minesweeper, Nine Moons, The Pigeon Yard, Thin Ice and Three Lies. Python and the AI libraries are inside, so nothing else has to be installed. The games open in Microsoft Edge or Google Chrome if there is one, otherwise in the default browser.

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

### With a package manager

These work once a version has been released. Chocolatey and Homebrew also avoid the warnings above.

**Windows, [Chocolatey](https://chocolatey.org)**. Download `games-ai.<version>.nupkg` from the [Releases page](https://github.com/tasriyan/games-ai/releases), open a terminal as administrator in that folder and run:

```powershell
choco install games-ai --source .
```

When the package is on chocolatey.org too, `choco install games-ai` is enough. The games are installed for the user who runs the command.

**macOS, [Homebrew](https://brew.sh)**:

```bash
brew tap tasriyan/games-ai https://github.com/tasriyan/games-ai
brew install --cask tasriyan/games-ai/games-ai
```

**Debian, Ubuntu, Mint** and **Fedora**, with the `.deb` or `.rpm` from the Releases page, for everyone on the computer:

```bash
sudo apt install ./games-ai_<version>_amd64.deb
sudo dnf install ./games-ai-<version>-1.x86_64.rpm
```

There the commands are `games-ai-minesweeper`, `games-ai-nine-moons`, `games-ai-pigeon-yard`, `games-ai-thin-ice` and `games-ai-three-lies`. They need glibc 2.35 or newer: Ubuntu 22.04, Debian 12 or later.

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
- **Package managers**: `choco uninstall games-ai`, `brew uninstall --cask games-ai`, `sudo apt remove games-ai` or `sudo dnf remove games-ai`

Saves are kept. Delete the folder above to remove them too.

## Building

An installer is built on the system it is for, with Python 3.13 (and [NSIS](https://nsis.sourceforge.io) on Windows):

```bash
python -m pip install -r installer/requirements.txt
python installer/build.py --version 1.0.0
```

The installer appears in `installer/dist`. Use a fresh virtual environment, so that nothing else you have installed gets packed. A Linux build runs on systems at least as new as the one it was built on.

`python installer/packages.py chocolatey` (on Windows) or `linux` then wraps the result for the package managers.

## Releasing

Push a version tag from `main`:

```bash
git tag v1.0.0
git push origin v1.0.0
```

[The Installers workflow](../.github/workflows/installers.yml) builds every installer and package, installs each one and checks that the games start. If all of that passes, it:

1. publishes them on the Releases page, with their checksums,
2. commits the new version and checksums to `Casks/games-ai.rb` on `main`, which is where Homebrew looks,
3. sends the package to chocolatey.org, if the repository has a secret named `CHOCOLATEY_API_KEY`. The key comes from your account page on chocolatey.org, and their moderators review a version before it is listed.

To try a build without publishing, run the workflow from the Actions tab.

| File | What it does |
|---|---|
| `build.py` | Builds the installer for this system |
| `packages.py` | Wraps the built games for Chocolatey, Homebrew, apt and dnf |
| `games.py` | The list of games. A new game is added here, and to `windows/setup.nsi` |
| `games.spec` | What PyInstaller packs |
| `launcher.py` | Starts an installed game with its saves in the player's own folder |
| `ai_check.py` | Checks that a build can load its AI libraries |
| `smoke.py` | Checks that installed games start: `python installer/smoke.py <folder with the games>` |
| `windows/`, `linux/` | The setup scripts |
| `chocolatey/`, `homebrew/` | The Chocolatey package and the Homebrew cask, before the version is filled in |
| `icons/` | The icons. `games-ai.svg` is the source of the installer's own |
