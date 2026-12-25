"""
Check built or installed games: each one starts, serves its page and the page's files, and saves in the
player's folder; the ones with AI can load their AI libraries.

    python installer/smoke.py <folder with the games>
"""
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from games import GAMES

START_SECONDS = 60


def program(folder, game):
    if sys.platform == "win32":
        return os.path.join(folder, f"{game.title}.exe")
    if sys.platform == "darwin":
        return os.path.join(folder, f"{game.title}.app", "Contents", "MacOS", game.title)
    return os.path.join(folder, game.slug)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def get(url):
    with urllib.request.urlopen(url, timeout=5) as reply:
        return reply.read().decode("utf-8", "replace")


def check(folder, game, home):
    exe = program(folder, game)
    env = {**os.environ, "GAMES_AI_HOME": home}
    port = free_port()
    process = subprocess.Popen([exe, "--no-browser", "--port", str(port)], env=env)
    try:
        page, began = None, time.monotonic()
        while page is None:
            if process.poll() is not None:
                return f"stopped at once with exit code {process.returncode}"
            if time.monotonic() - began > START_SECONDS:
                return "did not answer in time"
            try:
                page = get(f"http://127.0.0.1:{port}/")
            except OSError:
                time.sleep(0.2)
        files = re.findall(r'(?:src|href)="(/static/[^"]+)"', page)
        if not files:
            return "the page names no files"
        for name in files:
            get(f"http://127.0.0.1:{port}{name}")
    except OSError as e:
        return f"a file is missing: {e}"
    finally:
        process.terminate()
        process.wait(10)
    if not os.path.isfile(os.path.join(home, game.package, "game.log")):
        return "nothing was written to the player's folder"
    if game.ai:
        try:
            code = subprocess.run([exe, "--check-ai"], env=env, timeout=120).returncode
        except subprocess.TimeoutExpired:
            return "the AI libraries took too long to load"
        if code:
            return f"the AI libraries do not load (exit code {code})"
    return ""


def main():
    folder = os.path.abspath(sys.argv[1])
    failed = False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        with ThreadPoolExecutor(len(GAMES)) as pool:
            problems = list(pool.map(lambda game: check(folder, game, home), GAMES))
        for game, problem in zip(GAMES, problems):
            print(f"{'FAIL' if problem else 'ok  '}  {game.title}{': ' + problem if problem else ''}")
            if problem:
                failed = True
                log = os.path.join(home, game.package, "game.log")
                if os.path.isfile(log):
                    with open(log, encoding="utf-8", errors="replace") as f:
                        print(f.read()[-4000:])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
