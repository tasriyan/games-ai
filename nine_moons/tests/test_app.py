"""The local server: it serves the page, guards its doors, and carries her words to the page."""
import http.client
import json
import os
import re
import tempfile
import threading
import time
import unittest
from unittest import mock

from nine_moons.web import app as web_app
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


def soon(what, seconds=5.0) -> bool:
    """Whether it happens before long."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if what():
            return True
        time.sleep(.005)
    return False


class WhenTheWindowGoes(unittest.TestCase):
    """A window that is closed ends the game. One that only stops listening doesn't: most likely the computer has gone to sleep."""

    def setUp(self):
        quick = mock.patch.multiple(web_app, HEARTBEAT_SECONDS=.02, CLOSE_GRACE_SECONDS=.1, LOST_GRACE_SECONDS=30.0, LOOK_SECONDS=.02)
        quick.start()
        self.addCleanup(quick.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = MoonApp(os.path.join(folder.name, "save"), os.path.join(folder.name, "no-settings.json"),
                           port=0, open_browser=False, auto_exit=True)
        self.app.start()
        self.addCleanup(self.app.stop)
        self.port = self.app.port

    def ask(self, method, path) -> int:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request(method, path, headers={"X-Moon-Key": self.app.key})
        status = conn.getresponse().status
        conn.close()
        return status

    def window(self):
        """A page that listens."""
        there = self.app.hub.count()
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", f"/api/events?k={self.app.key}")
        stream = conn.getresponse()
        self.addCleanup(stream.close)       # it listens until then, unless a test closes it
        self.assertEqual(stream.status, 200)
        self.assertTrue(soon(lambda: self.app.hub.count() == there + 1))
        return stream

    def close(self, window, goodbye):
        """The page is closed and says goodbye, or its stream is cut without a word."""
        if goodbye:
            self.assertEqual(self.ask("POST", "/api/goodbye"), 200)
        there = self.app.hub.count()
        window.close()
        self.assertTrue(soon(lambda: self.app.hub.count() == there - 1), "the server has not noticed")

    def test_a_closed_window_ends_the_game(self):
        self.assertFalse(self.app.stopping.wait(.3), "no window has opened yet, so it waits")
        self.close(self.window(), goodbye=True)
        self.assertTrue(self.app.stopping.wait(5))

    def test_a_reload_does_not(self):
        with mock.patch.object(web_app, "CLOSE_GRACE_SECONDS", 30.0):     # so that a slow computer has the time to come back
            self.close(self.window(), goodbye=True)
            again = self.window()
        self.assertFalse(self.app.stopping.wait(.3))
        self.close(again, goodbye=False)
        self.assertFalse(self.app.stopping.wait(.3), "the goodbye was the one of the reload")

    def test_with_two_windows_the_last_one_counts(self):
        first, second = self.window(), self.window()
        self.close(first, goodbye=True)
        self.assertFalse(self.app.stopping.wait(.3))
        self.close(second, goodbye=False)
        self.assertFalse(self.app.stopping.wait(.3), "the goodbye was the other window's")

    def test_a_window_that_goes_without_a_word_is_waited_for(self):
        self.close(self.window(), goodbye=False)
        self.assertFalse(self.app.stopping.wait(.3))
        self.assertEqual(self.ask("GET", "/api/state"), 200, "the page finds the game again with the key it has")
        again = self.window()
        with mock.patch.object(web_app, "LOST_GRACE_SECONDS", .1):
            self.assertFalse(self.app.stopping.wait(.3), "nothing is waited for any more")
        self.close(again, goodbye=True)
        self.assertTrue(self.app.stopping.wait(5))

    def test_but_not_for_ever(self):
        with mock.patch.object(web_app, "LOST_GRACE_SECONDS", .3):
            self.close(self.window(), goodbye=False)
            self.assertTrue(self.app.stopping.wait(5))

    def test_the_time_asleep_does_not_count(self):
        asleep = [0]
        with mock.patch.object(web_app, "LOST_GRACE_SECONDS", .6), \
                mock.patch.object(web_app.time, "monotonic", lambda now=time.monotonic: now() + asleep[0]):
            self.close(self.window(), goodbye=False)
            asleep[0] = 3600
            self.assertFalse(self.app.stopping.wait(.3))
            self.assertTrue(self.app.stopping.wait(5))

    def test_a_reload_after_a_long_wait_still_finds_the_game(self):
        self.close(self.window(), goodbye=False)
        self.assertFalse(self.app.stopping.wait(.6))
        with mock.patch.object(web_app, "CLOSE_GRACE_SECONDS", .5):
            self.assertEqual(self.ask("POST", "/api/goodbye"), 200)
            self.assertFalse(self.app.stopping.wait(.1), "its few seconds begin with the goodbye")
            self.window()
            self.assertFalse(self.app.stopping.wait(.6))

    def test_a_late_word_that_the_last_window_has_gone_is_checked(self):
        self.window()
        with mock.patch.object(web_app, "LOST_GRACE_SECONDS", .1):
            self.app.hub.on_change(0)                          # two threads tell it, and the older news can come last
            self.assertFalse(self.app.stopping.wait(.3), "a window is open")

    def test_the_page_says_the_goodbye_the_server_waits_for(self):
        with open(os.path.join(web_app.STATIC_DIR, "js", "app.js"), "r", encoding="utf-8") as f:
            said = re.search(r"addEventListener\('pagehide', .*?fetch\('/api/([\w-]+)', \{([^{]*)", f.read(), re.S)
        self.assertEqual(said[1], "goodbye")
        self.assertIn(said[1], self.app.actions)
        self.assertIn("keepalive: true", said[2], "without it the browser drops the goodbye together with the page")


if __name__ == "__main__":
    unittest.main()
