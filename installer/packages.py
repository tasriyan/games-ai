"""
Wrap what build.py made for package managers. Run build.py first.

    python installer/packages.py chocolatey    games-ai.<version>.nupkg, on Windows (needs choco)
    python installer/packages.py linux         .deb and .rpm, on Linux (needs nfpm: https://nfpm.goreleaser.com)
    python installer/packages.py homebrew      games-ai.rb, a Homebrew cask for the two macOS installers

Results go to installer/dist, except the cask, which goes where --output says.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import sys

from build import DIST, FROZEN, HERE, WORK, run
from games import APP_NAME, GAMES

REPO = "https://github.com/tasriyan/games-ai"


def sha256(path: str) -> str:
    if not os.path.isfile(path):
        sys.exit(f"{path} is missing. Build the installer first.")
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path: str, text: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def chocolatey(version: str, args):
    setup = os.path.join(DIST, f"{APP_NAME}-{version}-windows-x64-setup.exe")
    checksum = sha256(setup)
    stage = os.path.join(WORK, "chocolatey")
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(os.path.join(HERE, "chocolatey"), stage)
    tools = os.path.join(stage, "tools")
    shutil.copy(setup, tools)
    shutil.copy(os.path.join(os.path.dirname(HERE), "LICENSE"), os.path.join(tools, "LICENSE.txt"))
    # Chocolatey asks for this in every package that carries a program.
    write(os.path.join(tools, "VERIFICATION.txt"),
          "VERIFICATION\n\n"
          "The setup program in this package is the one published by the same author at\n"
          f"{REPO}/releases/download/v{version}/{os.path.basename(setup)}\n\n"
          f"SHA256: {checksum}\n\n"
          "Compare it with:  Get-FileHash <file> -Algorithm SHA256\n")
    run("choco", "pack", os.path.join(stage, "games-ai.nuspec"), "--version", version, "--output-directory", DIST)


def linux(version: str, args):
    root = os.path.join(WORK, "linux")
    shutil.rmtree(root, ignore_errors=True)
    contents = [{"src": os.path.join(FROZEN, "games-ai"), "dst": "/opt/games-ai", "type": "tree"}]
    for game in GAMES:
        name = f"games-ai-{game.slug}"     # "minesweeper" alone could clash with another package
        entry = os.path.join(root, f"{name}.desktop")
        write(entry, "[Desktop Entry]\nType=Application\n"
                     f"Name={game.title}\nComment={game.about}\nExec={name}\nIcon={name}\n"
                     "Categories=Game;BoardGame;\nTerminal=false\n")
        contents += [
            {"src": f"/opt/games-ai/{game.slug}", "dst": f"/usr/bin/{name}", "type": "symlink"},
            {"src": entry, "dst": f"/usr/share/applications/{name}.desktop", "file_info": {"mode": 0o644}},
            {"src": os.path.join(HERE, "icons", f"{game.package}.png"),
             "dst": f"/usr/share/icons/hicolor/512x512/apps/{name}.png", "file_info": {"mode": 0o644}},
        ]
    contents.append({"src": os.path.join(os.path.dirname(HERE), "LICENSE"), "dst": "/usr/share/doc/games-ai/copyright",
                     "file_info": {"mode": 0o644}})
    glibc = platform.libc_ver()[1]      # the games run on this system's version and newer ones
    config = os.path.join(root, "nfpm.json")    # nfpm reads YAML, and JSON is YAML
    write(config, json.dumps({
        "name": "games-ai", "version": version, "platform": "linux",
        "arch": "arm64" if platform.machine() == "aarch64" else "amd64",
        "section": "games", "priority": "optional", "license": "MIT", "homepage": REPO,
        "maintainer": "tasriyan <tasriyan@users.noreply.github.com>",
        "description": "Four classic games reimagined with small AI features.\n"
                       "Minesweeper, Nine Moons, The Pigeon Yard and Thin Ice.",
        "contents": contents,
        "overrides": {"deb": {"depends": [f"libc6 (>= {glibc})"]}, "rpm": {"depends": [f"glibc >= {glibc}"]}},
    }, indent=2))
    for kind in ("deb", "rpm"):
        run("nfpm", "package", "--config", config, "--packager", kind, "--target", DIST)


def homebrew(version: str, args):
    with open(os.path.join(HERE, "homebrew", "games-ai.rb"), encoding="utf-8") as f:
        cask = f.read()
    for name, value in {
        "VERSION": version,
        "SHA_ARM64": sha256(os.path.join(DIST, f"{APP_NAME}-{version}-macos-arm64.pkg")),
        "SHA_X64": sha256(os.path.join(DIST, f"{APP_NAME}-{version}-macos-x64.pkg")),
        "BASE_URL": args.base_url or f"{REPO}/releases/download/v#{{version}}",
    }.items():
        cask = cask.replace(f"@{name}@", value)
    write(os.path.abspath(args.output), cask)
    print(f"Wrote {args.output}")


def main():
    kinds = {"chocolatey": chocolatey, "linux": linux, "homebrew": homebrew}
    parser = argparse.ArgumentParser(description="Wrap the built games for package managers.")
    parser.add_argument("kind", choices=kinds)
    parser.add_argument("--version", default="1.0.0", help="the version build.py was given (default 1.0.0)")
    parser.add_argument("--output", default=os.path.join(DIST, "games-ai.rb"), help="homebrew: the file to write")
    parser.add_argument("--base-url", help="homebrew: where the installers are, for trying a cask before a release")
    args = parser.parse_args()
    os.makedirs(DIST, exist_ok=True)
    try:
        kinds[args.kind](args.version.lstrip("v"), args)
    except FileNotFoundError as e:
        sys.exit(f"{args.kind} needs a program that is not installed: {e}")


if __name__ == "__main__":
    main()
