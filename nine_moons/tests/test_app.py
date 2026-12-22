"""The local server: it serves the page, guards its doors, and carries her words to the page."""
import http.client
import json
import os
import tempfile
import threading
import time
import unittest

from nine_moons.web.app import STATIC_DIR, MoonApp

NIGHT = "2026-12-20"


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.app = MoonApp(os.path.join(cls.dir.name, "save"), os.path.join(cls.dir.name, "no-settings.json"),
                          port=0, open_browser=False, auto_exit=False)
        cls.app.prefs.update({"model": False})
        cls.app.start()
        cls.host = f"127.0.0.1:{cls.app.port}"

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.dir.cleanup()

    def ask(self, method, path, body=None, key=True, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=5)
        send = {"Host": self.host}
        if key:
            send["X-Moon-Key"] = self.app.key
        if body is not None:
            send["Content-Type"] = "application/json"
        send.update(headers or {})
        conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=send)
        reply = conn.getresponse()
        raw = reply.read()
        conn.close()
        kind = reply.getheader("Content-Type", "")
        return reply.status, (json.loads(raw) if kind.startswith("application/json") else raw.decode("utf-8")), kind

    def test_the_page_carries_its_key(self):
        status, page, kind = self.ask("GET", "/", key=False)
        self.assertEqual(status, 200)
        self.assertTrue(kind.startswith("text/html"))
        self.assertIn(self.app.key, page)
        self.assertNotIn("__MOON_KEY__", page)

    def test_every_file_the_page_asks_for_is_served(self):
        status, page, _ = self.ask("GET", "/", key=False)
        import re
        wanted = set(re.findall(r'(?:href|src)="(/static/[^"]+)"', page))
        self.assertTrue(any(path.endswith(".js") for path in wanted) and any(path.endswith(".css") for path in wanted), wanted)
        for name in os.listdir(os.path.join(STATIC_DIR, "js")):
            wanted.add("/static/js/" + name)
        for path in sorted(wanted):
            status, _, kind = self.ask("GET", path, key=False)
            self.assertEqual(status, 200, path)
            if path.endswith(".js"):
                self.assertTrue(kind.startswith("text/javascript"), path)

    def test_the_state_needs_the_key(self):
        self.assertEqual(self.ask("GET", "/api/state", key=False)[0], 403)
        status, state, _ = self.ask("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(len(state["moons"]), 12)
        self.assertEqual(state["moons"][11], {"name": "Cold", "temper": "curt and exact; wastes nothing"})
        self.assertEqual(set(state["prefs"]), {"sound", "flying", "model"})
        self.assertIn("totals", state["almanac"])
        self.assertNotIn("api_key", json.dumps(state))

    def test_other_sites_and_other_hosts_are_turned_away(self):
        body = {"night": NIGHT, "result": "sun", "game": "intruder"}
        self.assertEqual(self.ask("POST", "/api/result", body, headers={"Origin": "https://example.com"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/result", body, headers={"Host": "evil.example:80"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/result", body, key=False)[0], 403)
        self.assertEqual(self.ask("GET", "/api/state", headers={"Host": "evil.example"})[0], 403)
        self.assertNotIn(NIGHT, self.app.almanac.all()["nights"], "nothing was written for the night they named")

    def test_files_outside_the_static_folder_are_not_served(self):
        for path in ("/static/../app.py", "/static/..%2Fapp.py", "/static/js/../../prefs.py", "/app.py", "/static/"):
            self.assertEqual(self.ask("GET", path, key=False)[0], 404, path)

    def test_unknown_and_malformed_requests(self):
        self.assertEqual(self.ask("POST", "/api/fly-to-the-moon", {})[0], 404)
        self.assertEqual(self.ask("POST", "/api/result", [1, 2])[0], 400)
        self.assertEqual(self.ask("POST", "/api/moment", {"beat": "x" * 20000})[0], 413)
        status, answer, _ = self.ask("POST", "/api/result", {"night": "whenever", "result": "sun"})
        self.assertEqual((status, answer["ok"]), (200, False))

    def test_a_result_is_written_into_the_almanac(self):
        status, answer, _ = self.ask("POST", "/api/result", {"night": "2026-12-24", "result": "sun", "game": "full-moon-game"},
                                     headers={"Origin": f"http://{self.host}"})
        self.assertEqual(status, 200)
        self.assertTrue(answer["ok"] and answer["eclipse"])
        self.assertEqual(answer["almanac"]["nights"]["2026-12-24"]["sun"], 1)
        self.assertTrue(os.path.exists(os.path.join(self.dir.name, "save", "almanac.json")))

    def test_preferences_are_kept(self):
        status, answer, _ = self.ask("POST", "/api/prefs", {"sound": True, "flying": False, "colour": "green", "model": False})
        self.assertEqual(answer["prefs"], {"sound": True, "flying": False, "model": False})
        self.assertEqual(answer["voice"]["status"], "builtin")
        self.ask("POST", "/api/prefs", {"sound": False, "flying": True})

    def test_her_words_reach_the_page(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=5)
        conn.request("GET", f"/api/events?k={self.app.key}", headers={"Host": self.host})
        stream = conn.getresponse()
        self.assertEqual(stream.status, 200)
        self.assertTrue(stream.getheader("Content-Type").startswith("text/event-stream"))
        got = {}

        def read():
            event = ""
            while "say" not in got:
                line = stream.readline().decode("utf-8").rstrip("\n")
                if line.startswith("event: "):
                    event = line[7:]
                elif line.startswith("data: ") and event:
                    got[event] = json.loads(line[6:])

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        time.sleep(0.2)
        status, answer, _ = self.ask("POST", "/api/moment", {"beat": "hello", "facts": {}, "night": NIGHT, "game": "g1"})
        self.assertEqual(answer, {"ok": True, "spoke": True, "waiting": False})
        reader.join(3)
        conn.close()
        self.assertIn(got["say"]["text"], ["Nine each. Begin.", "You first. It will not help."])
        self.assertEqual(got["say"]["source"], "builtin")

    def test_the_stream_needs_the_key_too(self):
        self.assertEqual(self.ask("GET", "/api/events", key=False)[0], 403)


class ClosingTest(unittest.TestCase):
    """The game stops by itself once its window has been closed, and not before a window ever opened."""

    def test_it_stops_when_the_last_window_closes(self):
        from nine_moons.web import app as web_app
        grace, web_app.CLOSE_GRACE_SECONDS = web_app.CLOSE_GRACE_SECONDS, 0.3
        folder = tempfile.TemporaryDirectory()
        app = MoonApp(os.path.join(folder.name, "save"), os.path.join(folder.name, "no-settings.json"),
                      port=0, open_browser=False, auto_exit=True)
        try:
            app.start()
            time.sleep(0.6)
            self.assertFalse(app.stopping.is_set(), "no window has opened yet, so it waits")
            conn = http.client.HTTPConnection("127.0.0.1", app.port, timeout=5)
            conn.request("GET", f"/api/events?k={app.key}", headers={"Host": f"127.0.0.1:{app.port}"})
            stream = conn.getresponse()
            self.assertEqual(stream.status, 200)
            stream.readline()
            self.assertFalse(app.stopping.is_set())
            stream.close()
            conn.close()
            # The server only learns the window is gone when it next writes to it.
            deadline = time.time() + 30
            while not app.stopping.is_set() and time.time() < deadline:
                app.hub.send("voice", {})
                time.sleep(0.2)
            self.assertTrue(app.stopping.is_set(), "it stops once the window has gone")
        finally:
            web_app.CLOSE_GRACE_SECONDS = grace
            app.stop()
            folder.cleanup()


if __name__ == "__main__":
    unittest.main()
