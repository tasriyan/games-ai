"""The local server: it serves the page, guards its doors, asks for the opponent's choice and keeps the album."""
import http.client
import json
import os
import re
import tempfile
import threading
import time
import unittest
from unittest import mock

from thin_ice.tests.fakes import FakeOllama, record, slate
from thin_ice.web import app as web_app
from thin_ice.web.app import STATIC_DIR, PondApp
from thin_ice.web.prefs import DEFAULTS, Prefs


class AppCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.fake = FakeOllama()
        cls.app = PondApp(os.path.join(cls.dir.name, "save"), port=0, open_browser=False, auto_exit=False, ollama=cls.fake, deadline=1.5)
        cls.app.start()
        cls.host = f"127.0.0.1:{cls.app.port}"
        cls.wait_for("bonsai-2:9b")

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.dir.cleanup()

    @classmethod
    def wait_for(cls, model):
        for _ in range(150):
            public = cls.app.voice.public()
            if public["model"] == model and public["status"] == "ready":
                return
            time.sleep(0.02)
        raise AssertionError(f"{model} never became ready: {cls.app.voice.public()}")

    def ask(self, method, path, body=None, key=True, headers=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=5)
        send = {"Host": self.host}
        if key:
            send["X-Pond-Key"] = self.app.key
        if body is not None or raw is not None:
            send["Content-Type"] = "application/json"
        send.update(headers or {})
        conn.request(method, path, body=raw if raw is not None else (json.dumps(body) if body is not None else None), headers=send)
        reply = conn.getresponse()
        data = reply.read()
        conn.close()
        kind = reply.getheader("Content-Type", "")
        return reply.status, (json.loads(data) if kind.startswith("application/json") else data.decode("utf-8")), kind


class AppTest(AppCase):
    def test_the_page_carries_its_key(self):
        status, page, kind = self.ask("GET", "/", key=False)
        self.assertEqual(status, 200)
        self.assertTrue(kind.startswith("text/html"))
        self.assertIn(self.app.key, page)
        self.assertNotIn("__POND_KEY__", page)

    def test_every_file_the_page_asks_for_is_served(self):
        _, page, _ = self.ask("GET", "/", key=False)
        wanted = set(re.findall(r'(?:href|src)="(/static/[^"]+)"', page))
        self.assertTrue(any(path.endswith(".js") for path in wanted) and any(path.endswith(".css") for path in wanted), wanted)
        for name in os.listdir(os.path.join(STATIC_DIR, "js")):
            wanted.add("/static/js/" + name)
            with open(os.path.join(STATIC_DIR, "js", name), "r", encoding="utf-8") as f:
                for other in re.findall(r"from '\./([\w.]+)'", f.read()):
                    self.assertTrue(os.path.exists(os.path.join(STATIC_DIR, "js", other)), f"{name} imports {other}")
        for path in sorted(wanted):
            status, _, kind = self.ask("GET", path, key=False)
            self.assertEqual(status, 200, path)
            if path.endswith(".js"):
                self.assertTrue(kind.startswith("text/javascript"), path)

    def test_every_part_of_the_page_the_script_reaches_for_is_there(self):
        _, page, _ = self.ask("GET", "/", key=False)
        with open(os.path.join(STATIC_DIR, "js", "app.js"), "r", encoding="utf-8") as f:
            script = f.read()
        there = set(re.findall(r'id="([\w-]+)"', page))
        reached = set(re.findall(r"\$\('([\w-]+)'\)", script))
        self.assertGreater(len(reached), 20)
        for wanted in sorted(reached):
            self.assertIn(wanted, there, f"the script uses #{wanted}")

    def test_the_page_is_one_the_server_alone_can_fill(self):
        _, page, _ = self.ask("GET", "/", key=False)
        outside = [url for url in re.findall(r'(?:href|src)="(https?://[^"]+)"', page) if not url.startswith("https://fonts.g")]
        self.assertEqual(outside, [], "nothing but the fonts comes from anywhere else")
        self.assertNotIn("<script>", page.replace('<script type="module"', ""), "no script written into the page")

    def test_the_state_needs_the_key(self):
        self.assertEqual(self.ask("GET", "/api/state", key=False)[0], 403)
        self.assertEqual(self.ask("GET", "/api/state", key=False, headers={"X-Pond-Key": "guess"})[0], 403)
        status, state, _ = self.ask("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(set(state), {"prefs", "album", "opponents", "voice"})
        self.assertEqual([o["name"] for o in state["opponents"]], ["Nils", "Greta", "The Ferryman"])
        self.assertEqual(set(state["prefs"]), set(DEFAULTS))
        self.assertEqual(state["voice"]["model"], "bonsai-2:9b")
        self.assertEqual(set(state["album"]), {"games", "tally"})
        self.assertNotIn("persona", json.dumps(state))
        self.assertNotIn("You are Nils", json.dumps(state))

    def test_other_sites_and_other_hosts_are_turned_away(self):
        body = {"game": "intruder", "record": record()}
        self.assertEqual(self.ask("POST", "/api/keep", body, headers={"Origin": "https://example.com"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/keep", body, headers={"Host": "evil.example:80"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/keep", body, key=False)[0], 403)
        self.assertEqual(self.ask("GET", "/api/state", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.ask("GET", "/", key=False, headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.ask("GET", f"/api/events?k=guess", key=False)[0], 403)
        self.assertNotIn("intruder", self.app.album._recorded)

    def test_files_outside_the_static_folder_are_not_served(self):
        for path in ("/static/../app.py", "/static/..%2Fapp.py", "/static/js/../../prefs.py", "/app.py", "/static/", "/static/js/app.py",
                     "/static/..%5Capp.py", "/save/album.json", "/static/../../save/prefs.json"):
            self.assertEqual(self.ask("GET", path, key=False)[0], 404, path)

    def test_unknown_and_malformed_requests(self):
        self.assertEqual(self.ask("POST", "/api/fall-in", {})[0], 404)
        self.assertEqual(self.ask("POST", "/api/choose", [1, 2])[0], 400)
        self.assertEqual(self.ask("POST", "/api/choose", raw="{ not json")[0], 400)
        self.assertEqual(self.ask("POST", "/api/chat", {"message": "x" * 30000})[0], 413)
        status, answer, _ = self.ask("POST", "/api/choose", {"who": "nils", "options": "all of them"})
        self.assertEqual((status, answer["ok"]), (200, False))

    def test_the_opponents_choice_comes_back_over_the_wire(self):
        self.fake.replies = ['{"move": "B", "say": "There is a fish under here, I saw it."}']
        status, answer, _ = self.ask("POST", "/api/choose", {"who": "nils", "game": "wire-1", "fallback": 0, "options": slate(),
                                                              "facts": {"move": 3, "lead": 0}}, headers={"Origin": f"http://{self.host}"})
        self.assertEqual(status, 200)
        self.assertEqual((answer["pick"], answer["say"], answer["by"]), (1, "There is a fish under here, I saw it.", {"pick": "model", "say": "model"}))
        _, state, _ = self.ask("GET", "/api/state")
        self.assertGreaterEqual(state["voice"]["choices"]["bonsai-2:9b"]["asked"], 1)
        self.assertTrue(os.path.exists(os.path.join(self.dir.name, "save", "choices.json")))

    def test_a_greeting_and_an_answer_come_back_over_the_wire(self):
        self.fake.replies = ["Come along, dear, the urn is hot.", "Thirty winters, dear, and never a cold cup."]
        _, hello, _ = self.ask("POST", "/api/say", {"who": "greta", "moment": "hello", "game": "wire-2"})
        self.assertEqual((hello["say"], hello["by"]), ("Come along, dear, the urn is hot.", "model"))
        _, reply, _ = self.ask("POST", "/api/chat", {"who": "greta", "message": "How long have you poured tea here?", "facts": {"move": 2, "lead": 0}})
        self.assertEqual((reply["ok"], reply["say"]), (True, "Thirty winters, dear, and never a cold cup."))

    def test_a_finished_game_goes_into_the_album_once(self):
        status, answer, _ = self.ask("POST", "/api/keep", {"game": "finished-1", "record": record("greta", "won")})
        self.assertEqual(status, 200)
        self.assertTrue(answer["ok"])
        game = answer["game"]
        self.assertEqual((game["who"], game["result"], game["by"], answer["moved"]), ("greta", "won", "pond", 0))
        self.assertEqual(answer["album"]["tally"]["greta"], {"games": 1, "you": 1, "them": 0, "draws": 0, "run": 1, "level": 0})
        _, again, _ = self.ask("POST", "/api/keep", {"game": "finished-1", "record": record("greta", "won")})
        self.assertEqual((again["again"], again["album"]["tally"]["greta"]["games"]), (True, 1))
        self.assertTrue(os.path.exists(os.path.join(self.dir.name, "save", "album.json")))
        _, state, _ = self.ask("GET", "/api/state")
        self.assertEqual(state["album"]["games"][0]["id"], game["id"])

        self.fake.replies = ['{"name": "kettle at dusk"}']
        _, named, _ = self.ask("POST", "/api/name", {"id": game["id"]})
        self.assertEqual((named["game"]["name"], named["game"]["by"]), ("Kettle at Dusk", "model"))
        _, same, _ = self.ask("POST", "/api/name", {"id": game["id"]})
        self.assertEqual(same["game"]["name"], "Kettle at Dusk", "a game is named once")
        self.assertFalse(self.ask("POST", "/api/name", {"id": 999})[1]["ok"])
        self.assertFalse(self.ask("POST", "/api/keep", {"game": "bad", "record": {"who": "greta"}})[1]["ok"])

        _, second, _ = self.ask("POST", "/api/keep", {"game": "finished-2", "record": record("greta", "won")})
        self.assertEqual((second["moved"], second["album"]["tally"]["greta"]["level"]), (1, 1), "two wins running and she plays sharper")

    def test_the_level_can_be_set_and_pinned(self):
        _, answer, _ = self.ask("POST", "/api/level", {"who": "ferryman", "level": -2})
        self.assertEqual((answer["ok"], answer["album"]["tally"]["ferryman"]["level"]), (True, -2))
        self.assertFalse(self.ask("POST", "/api/level", {"who": "ferryman", "level": 5})[1]["ok"])
        self.assertFalse(self.ask("POST", "/api/level", {"who": "nobody", "level": 0})[1]["ok"])
        self.ask("POST", "/api/prefs", {"pin": True})
        for i in range(3):
            _, kept, _ = self.ask("POST", "/api/keep", {"game": f"pinned-{i}", "record": record("ferryman", "won", level=-2)})
            self.assertEqual(kept["moved"], 0)
        self.assertEqual(kept["album"]["tally"]["ferryman"]["level"], -2)
        self.ask("POST", "/api/prefs", {"pin": False})
        self.ask("POST", "/api/level", {"who": "ferryman", "level": 0})

    def test_preferences_are_kept(self):
        _, answer, _ = self.ask("POST", "/api/prefs", {"who": "ferryman", "read": "mine", "colour": "green", "say": 9})
        self.assertEqual({k: answer["prefs"][k] for k in ("who", "read")}, {"who": "ferryman", "read": "mine"})
        self.assertEqual(set(answer["prefs"]), set(DEFAULTS))
        _, answer, _ = self.ask("POST", "/api/prefs", {"who": "stranger", "read": "everything", "pin": "yes", "model_name": "../../etc"})
        self.assertEqual({k: answer["prefs"][k] for k in ("who", "read", "pin")}, {"who": "ferryman", "read": "mine", "pin": False})
        self.assertNotEqual(answer["prefs"]["model_name"], "../../etc")
        with open(os.path.join(self.dir.name, "save", "prefs.json"), "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f)["read"], "mine")
        self.assertEqual(Prefs(os.path.join(self.dir.name, "save", "prefs.json")).get("who"), "ferryman")
        self.ask("POST", "/api/prefs", {"who": "nils", "read": "both"})

    def test_only_a_model_ollama_has_can_be_picked(self):
        _, answer, _ = self.ask("POST", "/api/prefs", {"model_name": "llama3.2:latest"})
        self.assertEqual(answer["prefs"]["model_name"], "llama3.2:latest")
        self.wait_for("llama3.2:latest")
        _, answer, _ = self.ask("POST", "/api/prefs", {"model_name": "made-up:1b"})
        self.assertEqual(answer["prefs"]["model_name"], "llama3.2:latest")
        self.ask("POST", "/api/prefs", {"model_name": "bonsai-2:9b"})
        self.wait_for("bonsai-2:9b")

    def test_turning_the_model_off_is_told_to_the_page(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=5)
        conn.request("GET", f"/api/events?k={self.app.key}", headers={"Host": self.host})
        stream = conn.getresponse()
        self.assertEqual(stream.status, 200)
        self.assertTrue(stream.getheader("Content-Type").startswith("text/event-stream"))
        got = []

        def read():
            event = ""
            while len(got) < 1:
                line = stream.readline().decode("utf-8").rstrip("\n")
                if line.startswith("event: "):
                    event = line[7:]
                elif line.startswith("data: ") and event:
                    got.append((event, json.loads(line[6:])))

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        time.sleep(0.2)
        _, answer, _ = self.ask("POST", "/api/prefs", {"model": False})
        self.assertEqual(answer["voice"]["status"], "rules")
        reader.join(3)
        conn.close()
        self.assertEqual((got[0][0], got[0][1]["status"]), ("voice", "rules"))
        self.ask("POST", "/api/prefs", {"model": True})
        self.wait_for("bonsai-2:9b")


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
        self.app = PondApp(os.path.join(folder.name, "save"), port=0, open_browser=False, auto_exit=True, ollama=FakeOllama())
        self.app.start()
        self.addCleanup(self.app.stop)
        self.port = self.app.port

    def ask(self, method, path) -> int:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request(method, path, headers={"X-Pond-Key": self.app.key})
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


class SecondCopyTest(unittest.TestCase):
    def test_when_the_port_is_taken_a_free_one_is_used(self):
        with tempfile.TemporaryDirectory() as folder:
            first = PondApp(os.path.join(folder, "a"), port=0, open_browser=False, auto_exit=False, ollama=FakeOllama())
            first.start()
            second = PondApp(os.path.join(folder, "b"), port=first.port, open_browser=False, auto_exit=False, ollama=FakeOllama())
            try:
                address = second.start()
                self.assertNotEqual(second.port, first.port)
                self.assertEqual(address, f"http://127.0.0.1:{second.port}/")
                self.assertNotEqual(second.key, first.key, "and each copy has a key of its own")
            finally:
                second.stop()
                first.stop()


if __name__ == "__main__":
    unittest.main()
