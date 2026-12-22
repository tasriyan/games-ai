"""The local server: it serves the page, guards its doors, asks for the neighbour's choice and keeps the loft."""
import http.client
import json
import os
import re
import tempfile
import threading
import time
import unittest

from long_nardi.tests.fakes import FakeOllama, option, record
from long_nardi.web.app import STATIC_DIR, YardApp
from long_nardi.web.prefs import DEFAULTS


class AppCase(unittest.TestCase):
    ollama = None

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.fake = FakeOllama()
        cls.app = YardApp(os.path.join(cls.dir.name, "save"), os.path.join(cls.dir.name, "no-settings.json"),
                          port=0, open_browser=False, auto_exit=False, ollama=cls.fake, deadline=1.5)
        cls.app.start()
        cls.host = f"127.0.0.1:{cls.app.port}"
        for _ in range(100):
            if cls.app.voice.public()["status"] == "ready":
                break
            time.sleep(0.02)

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.dir.cleanup()

    def ask(self, method, path, body=None, key=True, headers=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=5)
        send = {"Host": self.host}
        if key:
            send["X-Yard-Key"] = self.app.key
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
        self.assertNotIn("__YARD_KEY__", page)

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
        for wanted in sorted(set(re.findall(r"\$\('([\w-]+)'\)", script))):
            self.assertIn(wanted, there, f"the script uses #{wanted}")

    def test_the_state_needs_the_key(self):
        self.assertEqual(self.ask("GET", "/api/state", key=False)[0], 403)
        self.assertEqual(self.ask("GET", "/api/state", key=False, headers={"X-Yard-Key": "guess"})[0], 403)
        status, state, _ = self.ask("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(set(state), {"prefs", "loft", "neighbours", "voice"})
        self.assertEqual([nb["name"] for nb in state["neighbours"]], ["Tamar", "Rashid", "Professor Ashot"])
        self.assertEqual(set(state["prefs"]), set(DEFAULTS))
        self.assertEqual(state["voice"]["model"], "qwen3:8b")
        self.assertNotIn("persona", json.dumps(state))
        self.assertNotIn("You are Tamar", json.dumps(state))

    def test_other_sites_and_other_hosts_are_turned_away(self):
        body = {"game": "intruder", "bird": record()}
        self.assertEqual(self.ask("POST", "/api/hatch", body, headers={"Origin": "https://example.com"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/hatch", body, headers={"Host": "evil.example:80"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/hatch", body, key=False)[0], 403)
        self.assertEqual(self.ask("GET", "/api/state", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.ask("GET", "/", key=False, headers={"Host": "evil.example"})[0], 403)
        self.assertNotIn("intruder", self.app.loft._recorded)

    def test_files_outside_the_static_folder_are_not_served(self):
        for path in ("/static/../app.py", "/static/..%2Fapp.py", "/static/js/../../prefs.py", "/app.py", "/static/", "/static/js/app.py"):
            self.assertEqual(self.ask("GET", path, key=False)[0], 404, path)

    def test_unknown_and_malformed_requests(self):
        self.assertEqual(self.ask("POST", "/api/fly-away", {})[0], 404)
        self.assertEqual(self.ask("POST", "/api/choose", [1, 2])[0], 400)
        self.assertEqual(self.ask("POST", "/api/choose", raw="{ not json")[0], 400)
        self.assertEqual(self.ask("POST", "/api/chat", {"message": "x" * 30000})[0], 413)
        status, answer, _ = self.ask("POST", "/api/choose", {"who": "tamar", "options": "all of them"})
        self.assertEqual((status, answer["ok"]), (200, False))

    def test_the_neighbours_choice_comes_back_over_the_wire(self):
        self.fake.replies = ['{"move": "B", "say": "The pegs in my saucer are all counted."}']
        status, answer, _ = self.ask("POST", "/api/choose", {
            "who": "tamar", "game": "wire-1", "roll": [6, 5], "fallback": 0, "options": [option(), option(moves="19→22"), option(moves="16→21")],
            "facts": {"pips": 200, "yourPips": 205, "loft": 9, "home": 0, "yourHome": 0, "youStuck": False}},
            headers={"Origin": f"http://{self.host}"})
        self.assertEqual(status, 200)
        self.assertEqual((answer["pick"], answer["say"], answer["by"]), (1, "The pegs in my saucer are all counted.", {"pick": "model", "say": "model"}))

    def test_a_finished_game_goes_into_the_loft_once(self):
        status, answer, _ = self.ask("POST", "/api/hatch", {"game": "finished-1", "bird": record("rashid", won=True, mars=True)})
        self.assertEqual(status, 200)
        self.assertTrue(answer["ok"])
        bird = answer["bird"]
        self.assertEqual((bird["who"], bird["won"], bird["mars"], bird["by"]), ("rashid", True, True, "yard"))
        self.assertEqual(answer["loft"]["tally"]["rashid"], {"you": 2, "them": 0, "games": 1})
        _, again, _ = self.ask("POST", "/api/hatch", {"game": "finished-1", "bird": record("rashid", won=True, mars=True)})
        self.assertEqual((again["again"], again["loft"]["tally"]["rashid"]["games"]), (True, 1))
        self.assertTrue(os.path.exists(os.path.join(self.dir.name, "save", "loft.json")))
        _, state, _ = self.ask("GET", "/api/state")
        self.assertEqual(state["loft"]["birds"][0]["id"], bird["id"])

        self.fake.replies = ['{"name": "bicycle bell"}']
        _, named, _ = self.ask("POST", "/api/name", {"id": bird["id"]})
        self.assertEqual((named["bird"]["name"], named["bird"]["by"]), ("Bicycle Bell", "model"))
        _, same, _ = self.ask("POST", "/api/name", {"id": bird["id"]})
        self.assertEqual(same["bird"]["name"], "Bicycle Bell", "a bird is named once")
        self.assertFalse(self.ask("POST", "/api/name", {"id": 999})[1]["ok"])
        self.assertFalse(self.ask("POST", "/api/hatch", {"game": "bad", "bird": {"who": "tamar"}})[1]["ok"])

    def test_preferences_are_kept(self):
        _, answer, _ = self.ask("POST", "/api/prefs", {"sound": True, "game": "tight", "neighbour": "ashot", "colour": "green", "say": 9})
        self.assertEqual({k: answer["prefs"][k] for k in ("sound", "game", "neighbour")}, {"sound": True, "game": "tight", "neighbour": "ashot"})
        self.assertEqual(set(answer["prefs"]), set(DEFAULTS))
        _, answer, _ = self.ask("POST", "/api/prefs", {"game": "impossible", "neighbour": "stranger", "sound": "loud", "model_name": "../../etc"})
        self.assertEqual({k: answer["prefs"][k] for k in ("sound", "game", "neighbour")}, {"sound": True, "game": "tight", "neighbour": "ashot"})
        self.assertNotEqual(answer["prefs"]["model_name"], "../../etc")
        with open(os.path.join(self.dir.name, "save", "prefs.json"), "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f)["game"], "tight")
        self.ask("POST", "/api/prefs", {"sound": False, "game": "own", "neighbour": "tamar"})

    def test_only_a_model_ollama_has_can_be_picked(self):
        _, answer, _ = self.ask("POST", "/api/prefs", {"model_name": "llama3.2:latest"})
        self.assertEqual(answer["prefs"]["model_name"], "llama3.2:latest")
        for _ in range(100):
            if self.app.voice.public()["model"] == "llama3.2:latest" and self.app.voice.public()["status"] == "ready":
                break
            time.sleep(0.02)
        self.assertEqual(self.app.voice.public()["model"], "llama3.2:latest")
        _, answer, _ = self.ask("POST", "/api/prefs", {"model_name": "made-up:1b"})
        self.assertEqual(answer["prefs"]["model_name"], "llama3.2:latest")
        self.ask("POST", "/api/prefs", {"model_name": "qwen3:8b"})
        for _ in range(100):
            if self.app.voice.public()["model"] == "qwen3:8b" and self.app.voice.public()["status"] == "ready":
                break
            time.sleep(0.02)
        self.assertEqual(self.app.voice.public()["model"], "qwen3:8b")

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
        for _ in range(100):
            if self.app.voice.public()["status"] == "ready":
                break
            time.sleep(0.02)

    def test_the_stream_needs_the_key_too(self):
        self.assertEqual(self.ask("GET", "/api/events", key=False)[0], 403)

    def test_anyone_may_ask_whether_the_yard_is_running(self):
        status, answer, _ = self.ask("GET", "/api/ping", key=False)
        self.assertEqual((status, answer), (200, {"app": "pigeon-yard"}))


class ClosingTest(unittest.TestCase):
    """The game stops by itself once its window has been closed, and not before a window ever opened."""

    def test_it_stops_when_the_last_window_closes(self):
        from long_nardi.web import app as web_app
        grace, web_app.CLOSE_GRACE_SECONDS = web_app.CLOSE_GRACE_SECONDS, 0.3
        folder = tempfile.TemporaryDirectory()
        app = YardApp(os.path.join(folder.name, "save"), os.path.join(folder.name, "no-settings.json"),
                      port=0, open_browser=False, auto_exit=True, ollama=FakeOllama())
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
