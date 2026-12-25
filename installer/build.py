"""
Build the installer for the system this runs on.

    python -m pip install -r installer/requirements.txt
    python installer/build.py

The result is in installer/dist:
    Windows   Games-AI-<version>-windows-x64-setup.exe    (needs NSIS: https://nsis.sourceforge.io)
    macOS     Games-AI-<version>-macos-<arm64|x64>.pkg
    Linux     Games-AI-<version>-linux-<x64|arm64>.run

An installer can only be built on its own kind of system. .github/workflows/installers.yml builds all of them.
"""
import argparse
import io
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tarfile

from games import APP_NAME, GAMES

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "build")      # PyInstaller's scratch files
FROZEN = os.path.join(WORK, "frozen")   # the games as they will be installed
DIST = os.path.join(HERE, "dist")       # the finished installer


def run(*command, **kwargs):
    print(">", *command, flush=True)
    subprocess.run(command, check=True, **kwargs)


def freeze(version: str):
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
        "--workpath", os.path.join(WORK, "work"), "--distpath", FROZEN, os.path.join(HERE, "games.spec"),
        env={**os.environ, "GAMES_AI_VERSION": version})


def package_windows(version: str, output: str):
    makensis = shutil.which("makensis")
    if not makensis:
        usual = os.path.join(os.environ.get("ProgramFiles(x86)", ""), "NSIS", "makensis.exe")
        makensis = usual if os.path.isfile(usual) else sys.exit(
            "NSIS is needed to make the Windows installer. Get it from https://nsis.sourceforge.io and run this again.")
    run(makensis, "-V2", f"-DVERSION={version}", f"-DSOURCE={os.path.join(FROZEN, 'games-ai')}",
        f"-DOUTPUT={output}", os.path.join(HERE, "windows", "setup.nsi"))


def package_macos(version: str, output: str):
    root = os.path.join(WORK, "pkg-root")
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root)
    for game in GAMES:
        run("ditto", os.path.join(FROZEN, f"{game.title}.app"), os.path.join(root, f"{game.title}.app"))
    # Without this the macOS installer may "update" a copy of a game it finds elsewhere, such as in this folder.
    components = os.path.join(WORK, "components.plist")
    run("pkgbuild", "--analyze", "--root", root, components)
    with open(components, "rb") as f:
        found = plistlib.load(f)
    for component in found:
        component["BundleIsRelocatable"] = False
    with open(components, "wb") as f:
        plistlib.dump(found, f)
    part = os.path.join(WORK, "games-ai.pkg")
    run("pkgbuild", "--root", root, "--component-plist", components, "--identifier", "io.github.tasriyan.games-ai",
        "--version", version, "--install-location", f"/Applications/{APP_NAME}", part)
    run("productbuild", "--package", part, output)


def package_linux(version: str, output: str):
    """A shell script with the games packed behind it."""
    with open(os.path.join(HERE, "linux", "install.sh"), encoding="utf-8") as f:
        script = f.read().replace("@VERSION@", version)
    entries = "".join(f"{game.slug}|{game.title}|{game.about}\n" for game in GAMES)

    def add(tar, name, data: bytes, mode=0o644):
        info = tarfile.TarInfo(name)
        info.size, info.mode = len(data), mode
        tar.addfile(info, io.BytesIO(data))

    with open(output, "wb") as out:
        out.write(script.encode("utf-8"))
        with tarfile.open(fileobj=out, mode="w:gz") as tar:
            tar.add(os.path.join(FROZEN, "games-ai"), arcname=".")
            for game in GAMES:
                tar.add(os.path.join(HERE, "icons", f"{game.package}.png"), arcname=f"icons/{game.slug}.png")
            add(tar, "games.txt", entries.encode("utf-8"))
            with open(os.path.join(HERE, "linux", "uninstall.sh"), "rb") as f:
                add(tar, "uninstall.sh", f.read(), 0o755)
    os.chmod(output, 0o755)


def main():
    parser = argparse.ArgumentParser(description="Build the Games-AI installer for this system.")
    parser.add_argument("--version", default="1.0.0", help="version number, such as 1.2.0 (default 1.0.0)")
    parser.add_argument("--only", choices=("freeze", "package"), help="do just one of the two steps")
    args = parser.parse_args()
    version = args.version.lstrip("v")
    if not all(part.isdigit() for part in version.split(".")) or version.count(".") != 2:
        parser.error("the version must look like 1.2.0")

    arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    system, ending, package = {
        "win32": ("windows", "-setup.exe", package_windows),
        "darwin": ("macos", ".pkg", package_macos),
    }.get(sys.platform, ("linux", ".run", package_linux))

    if args.only != "package":
        freeze(version)
    if args.only != "freeze":
        os.makedirs(DIST, exist_ok=True)
        output = os.path.join(DIST, f"{APP_NAME}-{version}-{system}-{arch}{ending}")
        package(version, output)
        print(f"\nBuilt {output} ({os.path.getsize(output) / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
