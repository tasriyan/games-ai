"""
A small local web server for Nine Moons, built on the standard library only. It follows the server
of AI Minesweeper's hotel screen.

- Serves the page and its files from nine_moons/web/static.
- /api/events is a one-way stream (server-sent events) that carries the Moon's words to the page.
- /api/<action> takes what the player does.
- Listens on 127.0.0.1 only. Every /api call needs the key that is written into the page when it is
  served, so another web page open in the same browser cannot drive the game or read the almanac.
- Opens the page in its own window, and stops when that window is closed. When the computer goes to sleep the
  browser cuts the stream as well, but without the goodbye the page says when it is closed. Then it is waited for.
"""
import hmac
import json
import logging
import os
import queue
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from nine_moons.moon.almanac import Almanac
from nine_moons.moon.sky import MOONS
from nine_moons.moon.voice import MoonVoice
from nine_moons.web.prefs import Prefs

logger = logging.getLogger(__name__)

APP_ID = "nine-moons"
DEFAULT_PORT = 47619
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
HEARTBEAT_SECONDS = 1.0     # how often the stream is poked, which is also how fast a closed window is noticed
CLOSE_GRACE_SECONDS = 3.0   # after a window has said goodbye. A reload says it too, and reconnects well inside this
LOST_GRACE_SECONDS = 600.0  # after a window has gone without a word. The time the computer sleeps doesn't count
LOOK_SECONDS = 0.25         # how often it is looked for in the meantime
MAX_BODY = 16 * 1024

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
}


class Hub:
    """Fans messages out to every open page."""

    def __init__(self):
        self._clients = set()
        self._lock = threading.Lock()
        self.on_change = None
        self.ever_connected = False

    def add(self) -> queue.Queue:
        q = queue.Queue(maxsize=200)
        with self._lock:
            self._clients.add(q)
            self.ever_connected = True
        self._changed()
        return q

    def remove(self, q):
        with self._lock:
            self._clients.discard(q)
        self._changed()

    def count(self) -> int:
        with self._lock:
            return len(self._clients)

    def send(self, event: str, data: dict):
        payload = json.dumps(data, ensure_ascii=False)
        with self._lock:
            clients = list(self._clients)
        for q in clients:
            try:
                q.put_nowait((event, payload))
            except queue.Full:
                pass

    def _changed(self):
        count = self.count()
        logger.info(f"Game windows open: {count}")
        if self.on_change:
            self.on_change(count)


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows "reuse address" lets a second program take a port that is already in use. Never do that.
    allow_reuse_address = False


class _Handler(BaseHTTPRequestHandler):
    server_version = "NineMoons"

    def log_message(self, fmt, *args):
        logger.debug("%s - %s", self.address_string(), fmt % args)

    @property
    def app(self) -> "MoonApp":
        return self.server.app

    def _host_ok(self) -> bool:
        return self.headers.get("Host", "") in self.app.hosts

    def _key_ok(self, query: dict) -> bool:
        given = self.headers.get("X-Moon-Key") or (query.get("k") or [""])[0]
        return hmac.compare_digest(given.encode(), self.app.key.encode())

    def _send(self, status: int, body: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status: int = 200):
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _refuse(self, status: int, why: str):
        self._json({"ok": False, "error": why}, status)

    # ---- GET

    def do_GET(self):
        try:
            if not self._host_ok():
                return self._refuse(403, "Wrong host.")
            url = urlsplit(self.path)
            query = parse_qs(url.query)
            path = url.path

            if path in ("/", "/index.html"):
                return self._page()
            if path.startswith("/static/"):
                return self._file(os.path.join(STATIC_DIR, *path[len("/static/"):].split("/")))
            if path == "/favicon.ico":
                return self._file(os.path.join(STATIC_DIR, "moon.svg"))
            if path == "/api/ping":
                return self._json({"app": APP_ID})
            if not path.startswith("/api/"):
                return self._refuse(404, "Not found.")
            if not self._key_ok(query):
                return self._refuse(403, "Missing key.")
            if path == "/api/state":
                return self._json(self.app.state())
            if path == "/api/events":
                return self._events()
            return self._refuse(404, "Not found.")
        except (ConnectionError, OSError):
            pass
        except Exception as e:
            logger.error(f"Error handling GET {self.path}: {e}", exc_info=True)

    def _page(self):
        with open(os.path.join(STATIC_DIR, "index.html"), "r", encoding="utf-8") as f:
            html = f.read().replace("__MOON_KEY__", self.app.key)
        self._send(200, html.encode("utf-8"), CONTENT_TYPES[".html"])

    def _file(self, filename: str):
        real = os.path.realpath(filename)
        inside = os.path.realpath(STATIC_DIR)
        ext = os.path.splitext(real)[1].lower()
        if os.path.commonpath([real, inside]) != inside or ext not in CONTENT_TYPES or not os.path.isfile(real):
            return self._refuse(404, "Not found.")
        with open(real, "rb") as f:
            self._send(200, f.read(), CONTENT_TYPES[ext])

    def _events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        q = self.app.hub.add()
        try:
            self.wfile.write(b": hello\n\n")
            self.wfile.flush()
            while not self.app.stopping.is_set():
                try:
                    event, payload = q.get(timeout=HEARTBEAT_SECONDS)
                except queue.Empty:
                    self.wfile.write(b": beat\n\n")
                    self.wfile.flush()
                    continue
                self.wfile.write(f"event: {event}\ndata: {payload}\n\n".encode("utf-8"))
                self.wfile.flush()
        except (ConnectionError, OSError):
            pass
        finally:
            self.app.hub.remove(q)

    # ---- POST

    def do_POST(self):
        try:
            url = urlsplit(self.path)
            if not self._host_ok():
                return self._refuse(403, "Wrong host.")
            origin = self.headers.get("Origin")
            if origin and origin not in self.app.origins:
                return self._refuse(403, "Wrong origin.")
            if not self._key_ok({}):
                return self._refuse(403, "Missing key.")
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                return self._refuse(413, "Too large.")
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                return self._refuse(400, "Not JSON.")
            if not isinstance(data, dict):
                return self._refuse(400, "Not an object.")

            action = url.path[len("/api/"):] if url.path.startswith("/api/") else ""
            handler = self.app.actions.get(action)
            if handler is None:
                return self._refuse(404, "Not found.")
            self._json(handler(data))
        except (ConnectionError, OSError):
            pass
        except Exception as e:
            logger.error(f"Error handling POST {self.path}: {e}", exc_info=True)
            try:
                self._refuse(500, "Something went wrong in the game. See the console window.")
            except Exception:
                pass


class MoonApp:
    def __init__(self, save_dir: str, ai_settings_file: str,
                 port: int = DEFAULT_PORT, open_browser: bool = True, auto_exit: bool = True, connect=None):
        self.key = secrets.token_urlsafe(24)
        self.hub = Hub()
        self.stopping = threading.Event()
        self.port = 0
        self._port = port
        self._open_browser = open_browser
        self._auto_exit = auto_exit
        self._httpd = None
        self._goodbye, self._turn = False, 0
        self.hosts = set()
        self.origins = set()

        self.prefs = Prefs(os.path.join(save_dir, "prefs.json"))
        self.almanac = Almanac(os.path.join(save_dir, "almanac.json"))
        extra = {"connect": connect} if connect else {}
        self.voice = MoonVoice(ai_settings_file, self.almanac, self.prefs, self.hub.send, **extra)

        self.actions = {
            "moment": lambda d: self.voice.moment(str(d.get("beat", "")), d.get("facts"), str(d.get("night", "")), d.get("game")),
            "chat": lambda d: self.voice.chat(d.get("message", ""), str(d.get("night", "")), d.get("facts")),
            "result": self._result,
            "prefs": self._set_prefs,
            "quit": lambda d: self._quit(),
            "goodbye": lambda d: self._hear_goodbye(),
        }
        self.hub.on_change = self._clients_changed

    # ---- what the page can ask for

    def state(self) -> dict:
        """Everything the page needs to draw itself."""
        return {
            "prefs": self.prefs.all(),
            "almanac": self.almanac.all(),
            "moons": [{"name": name, "temper": temper} for name, temper, _ in MOONS],
            "voice": self.voice.public(),
        }

    def _result(self, data: dict) -> dict:
        outcome = self.almanac.record(str(data.get("night", "")), str(data.get("result", "")), data.get("game"))
        if outcome.get("ok"):
            outcome["almanac"] = self.almanac.all()
        return outcome

    def _set_prefs(self, data: dict) -> dict:
        wanted = data.get("model")
        if isinstance(wanted, bool) and wanted != self.prefs.get("model"):
            self.voice.set_wanted(wanted)
        self.prefs.update({k: v for k, v in data.items() if k != "model"})
        return {"ok": True, "prefs": self.prefs.all(), "voice": self.voice.public()}

    # ---- lifecycle

    def start(self) -> str:
        """Bind and start serving. Returns the address of the page."""
        self._httpd = self._bind(self._port)
        self._httpd.app = self
        self.port = self._httpd.server_address[1]
        self.hosts = {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}
        self.origins = {f"http://{h}" for h in self.hosts}
        threading.Thread(target=self._httpd.serve_forever, daemon=True).start()
        self.voice.start()
        return f"http://127.0.0.1:{self.port}/"

    def stop(self):
        self.stopping.set()
        self.hub.send("bye", {})
        time.sleep(0.3)
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()

    def run(self) -> int:
        if self._already_running(self._port):
            url = f"http://127.0.0.1:{self._port}/"
            logger.info(f"The game is already running. Opening another window on {url}")
            if self._open_browser:
                open_window(url)
            return 0

        url = self.start()
        print(f"\n  Nine Moons is running at {url}")
        print("  Close the game window to stop it (or press Ctrl+C here).\n")
        if self._open_browser:
            how = open_window(url)
            logger.info(f"Opened the game window with {how}")

        try:
            while not self.stopping.wait(0.5):
                pass
        except KeyboardInterrupt:
            logger.info("Interrupted from the console")
        self.stop()
        logger.info("Nine Moons stopped")
        return 0

    def _bind(self, port: int) -> ThreadingHTTPServer:
        try:
            return _Server(("127.0.0.1", port), _Handler)
        except OSError as e:
            logger.warning(f"Port {port} is taken ({e}); using a free one instead")
            return _Server(("127.0.0.1", 0), _Handler)

    @staticmethod
    def _already_running(port: int) -> bool:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=0.6) as r:
                return json.loads(r.read()).get("app") == APP_ID
        except Exception:
            return False

    def _clients_changed(self, count: int):
        """When the last window has been closed, stop. Closing the lid of the computer doesn't end a game."""
        self._turn += 1
        if count:
            self._goodbye = False
        elif self._auto_exit and self.hub.ever_connected and not self.stopping.is_set():
            threading.Thread(target=self._wait_for_a_window, args=(self._turn,), daemon=True).start()

    def _wait_for_a_window(self, turn: int):
        waited, before, told = 0.0, time.monotonic(), False
        while not self.stopping.wait(LOOK_SECONDS) and turn == self._turn and not self.hub.count():
            if not self._goodbye and waited > CLOSE_GRACE_SECONDS and not told:
                told = True
                logger.info("The game window doesn't listen any more. It is waited for, in case the computer goes to sleep: "
                            f"{LOST_GRACE_SECONDS / 60:.0f} minutes at most. Ctrl+C stops the game")
            now = time.monotonic()
            waited, before = waited + min(now - before, 2 * LOOK_SECONDS), now   # a longer step than that was spent asleep
            if waited >= (CLOSE_GRACE_SECONDS if self._goodbye else LOST_GRACE_SECONDS):
                logger.info("The game window was closed" if self._goodbye else "The game window is gone")
                self.stopping.set()

    def _hear_goodbye(self) -> dict:
        self._goodbye = True
        if not self.hub.count():
            self._clients_changed(0)   # it was waited for already. This may be a reload, so its few seconds begin now
        return {"ok": True}

    def _quit(self) -> dict:
        timer = threading.Timer(0.2, self.stopping.set)
        timer.daemon = True
        timer.start()
        return {"ok": True}


def _app_browsers() -> list:
    """(name, program) of each installed browser that can show a page in a window without tabs or an address bar."""
    if sys.platform == "win32":
        roots = [os.environ.get(name) for name in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData")]
        found = [(name, os.path.join(root, *tail)) for name, tail in (
            ("Microsoft Edge", ("Microsoft", "Edge", "Application", "msedge.exe")),
            ("Google Chrome", ("Google", "Chrome", "Application", "chrome.exe"))) for root in roots if root]
    elif sys.platform == "darwin":
        found = [(name, os.path.join(root, f"{name}.app", "Contents", "MacOS", name))
                 for name in ("Google Chrome", "Microsoft Edge", "Chromium")
                 for root in ("/Applications", os.path.expanduser("~/Applications"))]
    else:
        found = [(name, shutil.which(command) or "") for name, command in (
            ("Google Chrome", "google-chrome"), ("Google Chrome", "google-chrome-stable"),
            ("Microsoft Edge", "microsoft-edge"), ("Chromium", "chromium"), ("Chromium", "chromium-browser"))]
    return [(name, exe) for name, exe in found if os.path.isfile(exe)]


def open_window(url: str) -> str:
    """Open the game in a window of its own (Edge or Chrome 'app' window), or failing that a browser tab."""
    for name, exe in _app_browsers():
        try:
            subprocess.Popen([exe, f"--app={url}", "--window-size=1180,960"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return name
        except OSError as e:
            logger.warning(f"Could not start {name}: {e}")
    webbrowser.open(url)
    return "your default browser"
