"""The local server: it serves the page, guards its doors, and a whole night can be played over the wire."""
import http.client
import json
import os
import re
import tempfile
import threading
import time
import unittest
from unittest import mock

from three_lies.house.nights import GUESTS, NIGHTS, SIGNS
from three_lies.tests.fakes import FakeOllama, wait_for
from three_lies.web import app as web_app
from three_lies.web.app import STATIC_DIR, HouseApp
from three_lies.web.prefs import DEFAULTS, Prefs


class AppCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.fake = FakeOllama(read=lambda messages: json.dumps({"about": "B" if "coat" in messages[-1][1] else "E"}))
        cls.app = HouseApp(os.path.join(cls.dir.name, "save"), port=0, open_browser=False, auto_exit=False, ollama=cls.fake, deadline=1.5)
        cls.app.start()
        cls.host = f"127.0.0.1:{cls.app.port}"
        cls.wait_for("qwen3:8b")

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.dir.cleanup()

    @classmethod
    def wait_for(cls, model):
        for _ in range(150):
            public = cls.app.keeper.public()
            if public["model"] == model and public["status"] == "ready":
                return
            time.sleep(0.02)
        raise AssertionError(f"{model} never became ready: {cls.app.keeper.public()}")

    def ask(self, method, path, body=None, key=True, headers=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=5)
        send = {"Host": self.host}
        if key:
            send["X-House-Key"] = self.app.key
        if body is not None or raw is not None:
            send["Content-Type"] = "application/json"
        send.update(headers or {})
        conn.request(method, path, body=raw if raw is not None else (json.dumps(body) if body is not None else None), headers=send)
        reply = conn.getresponse()
        data = reply.read()
        conn.close()
        kind = reply.getheader("Content-Type", "")
        return reply.status, (json.loads(data) if kind.startswith("application/json") else data if kind.startswith("image/webp") else data.decode("utf-8")), kind

    def do(self, action, **data):
        status, answer, _ = self.ask("POST", f"/api/{action}", data)
        self.assertEqual(status, 200, (action, answer))
        return answer


class TheServer(AppCase):
    def test_the_page_carries_its_key(self):
        status, page, kind = self.ask("GET", "/", key=False)
        self.assertEqual(status, 200)
        self.assertTrue(kind.startswith("text/html"))
        self.assertIn(self.app.key, page)
        self.assertNotIn("__HOUSE_KEY__", page)

    def test_every_file_the_page_asks_for_is_served(self):
        _, page, _ = self.ask("GET", "/", key=False)
        wanted = set(re.findall(r'(?:href|src)="(/static/[^"]+)"', page)) | {"/static/pictures.json", "/static/outside/noise.glsl", "/static/outside/outside.glsl"}
        for name in os.listdir(STATIC_DIR):
            if name.endswith(".js"):
                wanted.add("/static/" + name)
                with open(os.path.join(STATIC_DIR, name), "r", encoding="utf-8") as f:
                    for other in re.findall(r"from '\./([\w.]+)'", f.read()):
                        self.assertTrue(os.path.exists(os.path.join(STATIC_DIR, other)), f"{name} imports {other}")
        kinds = {".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".glsl": "text/plain"}
        self.assertGreater(len(wanted), 8)
        for path in sorted(wanted):
            status, _, kind = self.ask("GET", path, key=False)
            self.assertEqual(status, 200, path)
            self.assertTrue(kind.startswith(kinds[os.path.splitext(path)[1]]), path)
        self.assertTrue(self.ask("GET", "/favicon.ico", key=False)[2].startswith("image/svg"))

    def test_every_part_of_the_page_the_script_reaches_for_is_there(self):
        _, page, _ = self.ask("GET", "/", key=False)
        with open(os.path.join(STATIC_DIR, "game.js"), "r", encoding="utf-8") as f:
            script = f.read()
        there = set(re.findall(r'id="([\w-]+)"', page)) | set(re.findall(r'id="([\w-]+)"', script))
        reached = set(re.findall(r"\$\('([\w-]+)'\)", script))
        self.assertGreater(len(reached), 20)
        for wanted in sorted(reached):
            self.assertIn(wanted, there, f"the script uses #{wanted}")

    def test_nothing_but_the_fonts_comes_from_anywhere_else(self):
        _, page, _ = self.ask("GET", "/", key=False)
        self.assertEqual([url for url in re.findall(r'(?:href|src)="(https?://[^"]+)"', page) if not url.startswith("https://fonts.g")], [])
        self.assertNotIn("<script>", page)
        for name in ("game.js", "window.js", "sound.js", "things.js", "style.css"):
            with open(os.path.join(STATIC_DIR, name), "r", encoding="utf-8") as f:
                self.assertEqual(re.findall(r"https?://(?!www\.w3\.org)\S+", f.read()), [], name)

    def test_the_page_doesnt_know_who_comes_when(self):
        """Whoever looks into the files of the page finds nine guests and three nights, and nothing that puts them together."""
        for name in os.listdir(STATIC_DIR):
            if name.endswith((".js", ".html", ".css")):
                with open(os.path.join(STATIC_DIR, name), "r", encoding="utf-8") as f:
                    text = f.read()
                for n, facts in NIGHTS.items():
                    self.assertNotIn(facts["name"], text, name)
                    self.assertNotIn(facts["open"]["title"], text, name)

    def test_the_state_needs_the_key(self):
        self.assertEqual(self.ask("GET", "/api/state", key=False)[0], 403)
        self.assertEqual(self.ask("GET", "/api/state", key=False, headers={"X-House-Key": "guess"})[0], 403)
        status, state, _ = self.ask("GET", "/api/state")
        self.assertEqual((status, set(state)), (200, {"ok", "prefs", "keeper", "visit"}))
        self.assertEqual(set(state["prefs"]), set(DEFAULTS))
        self.assertEqual(state["keeper"]["model"], "qwen3:8b")

    def test_other_sites_and_other_hosts_are_turned_away(self):
        self.assertEqual(self.ask("POST", "/api/prefs", {"sound": True}, headers={"Origin": "https://example.com"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/prefs", {"sound": True}, headers={"Host": "evil.example:80"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/prefs", {"sound": True}, key=False)[0], 403)
        self.assertEqual(self.ask("GET", "/api/state", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.ask("GET", "/", key=False, headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.ask("GET", "/api/events?k=guess", key=False)[0], 403)
        self.assertFalse(self.app.prefs.get("sound"))

    def test_files_outside_the_static_folder_are_not_served(self):
        for path in ("/static/../app.py", "/static/..%2Fapp.py", "/static/pictures/../../prefs.py", "/app.py", "/static/", "/static/app.py", "/static/..%5Capp.py", "/save/visits.json", "/static/../../save/prefs.json",
                     "/static/../../house/nights.py"):
            self.assertEqual(self.ask("GET", path, key=False)[0], 404, path)

    def test_unknown_and_malformed_requests(self):
        self.assertEqual(self.ask("POST", "/api/fall-in", {})[0], 404)
        self.assertEqual(self.ask("POST", "/api/ask", [1, 2])[0], 400)
        self.assertEqual(self.ask("POST", "/api/ask", raw="{ not json")[0], 400)
        self.assertEqual(self.ask("POST", "/api/tell", {"text": "x" * 30000})[0], 413)
        self.do("leave")
        for action, data in (("ask", {"sign": "coat"}), ("ask", {}), ("show", {"sign": ["coat"], "thing": {}}), ("card", {"card": 5}), ("arrive", {"night": "1"}), ("arrive", {"night": True}), ("arrive", {"night": 3}), ("enter", {}), ("tell", {"text": None}), ("look", {"thing": []}), ("out", {}), ("who", {}), ("again", {}), ("note", {"notes": 7})):
            answer = self.do(action, **data)
            self.assertFalse(answer["ok"], (action, data))
            self.assertTrue(answer["error"], action)
            self.assertEqual(answer["visit"]["at"], "title", action)

    def test_a_whole_night_over_the_wire(self):
        self.do("leave")
        self.assertEqual(self.do("arrive", night=1)["visit"]["at"], "outside")
        room = self.do("enter")["visit"]
        self.assertEqual((room["at"], room["night"]["tide"]), ("room", 0))
        for s in SIGNS:
            room = self.do("ask", sign=s)["visit"]
        told = json.dumps(room)
        self.assertNotIn("blame", told)
        self.assertNotIn('"end"', told)
        self.assertNotIn('"guest":', told, "and nothing says who it is before the card is in the door")
        self.assertEqual(room["night"]["tide"], 4)
        night = self.app.visit.night
        sign = next(s for s in SIGNS if night.proofs(s))
        self.assertTrue(self.do("doubt", sign=sign)["ok"])
        room = self.do("show", sign=sign, thing=list(night.proofs(sign))[0])["visit"]
        self.assertEqual((room["night"]["right"], room["night"]["tide"]), ({sign: night.truth(sign)}, 4))
        self.do("note", notes={"struck": {"coat": ["blue", "green"]}, "seen": ["cat"]})
        _, state, _ = self.ask("GET", "/api/state")
        self.assertEqual(state["visit"]["night"]["notes"], {"struck": {"coat": ["blue"]}, "seen": ["cat"]}, "a page that is loaded again finds everything as it was")
        end = self.do("card", card=NIGHTS[1]["guest"])["visit"]
        self.assertEqual((end["at"], end["night"]["end"]["won"]), ("open", True))
        self.assertEqual(self.do("out")["visit"]["at"], "home")
        front = self.do("leave")["visit"]
        self.assertEqual((front["at"], front["nights"][0]["won"], front["nights"][0]["name_of"], front["nights"][1]["open"], front["nights"][2]["open"]), ("title", True, GUESTS[NIGHTS[1]["guest"]]["name"], True, False))
        self.assertTrue(os.path.exists(os.path.join(self.dir.name, "save", "visits.json")))
        self.assertEqual(self.do("arrive", night=2)["visit"]["at"], "outside")
        self.do("leave")

    def test_something_typed_comes_back_with_what_was_understood(self):
        self.do("leave"), self.do("arrive", night=1), self.do("enter")
        self.assertEqual(self.do("tell", text="What colour was their coat?")["asked"], "coat")
        answer = self.do("tell", text="Is it cold up there?")
        self.assertEqual((answer["ok"], answer["visit"]["night"]["tide"]), (True, 1), "small talk costs nothing")
        self.assertTrue(answer["visit"]["say"])
        self.assertFalse(self.do("tell", text="   ")["ok"])
        self.do("leave")

    def test_preferences_are_kept(self):
        answer = self.do("prefs", sound=True, marks=False, colour="green", moving="yes")
        self.assertEqual({k: answer["prefs"][k] for k in ("sound", "marks", "moving")}, {"sound": True, "marks": False, "moving": True})
        self.assertEqual(set(answer["prefs"]), set(DEFAULTS))
        self.assertNotEqual(self.do("prefs", model_name="../../etc")["prefs"]["model_name"], "../../etc")
        self.assertTrue(Prefs(os.path.join(self.dir.name, "save", "prefs.json")).get("sound"))
        self.do("prefs", sound=False, marks=True)

    def test_only_a_model_ollama_has_can_be_picked(self):
        self.assertEqual(self.do("prefs", model_name="gemma3:4b")["prefs"]["model_name"], "gemma3:4b")
        self.wait_for("gemma3:4b")
        self.assertEqual(self.do("prefs", model_name="made-up:1b")["prefs"]["model_name"], "gemma3:4b")
        self.do("prefs", model_name="qwen3:8b")
        self.wait_for("qwen3:8b")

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
        self.assertEqual(self.do("prefs", model=False)["keeper"]["status"], "off")
        reader.join(3)
        conn.close()
        self.assertEqual((got[0][0], got[0][1]["status"]), ("keeper", "off"))
        self.do("prefs", model=True)
        self.wait_for("qwen3:8b")


class WhenTheWindowGoes(unittest.TestCase):
    """A window that is closed ends the game. One that only stops listening doesn't: most likely the computer has gone to sleep."""

    def setUp(self):
        self.before = {name: getattr(web_app, name) for name in ("HEARTBEAT_SECONDS", "CLOSE_GRACE_SECONDS", "LOST_GRACE_SECONDS", "LOOK_SECONDS")}
        web_app.HEARTBEAT_SECONDS, web_app.CLOSE_GRACE_SECONDS, web_app.LOST_GRACE_SECONDS, web_app.LOOK_SECONDS = .02, .2, 30.0, .02
        self.dir = tempfile.TemporaryDirectory()
        self.app = HouseApp(os.path.join(self.dir.name, "save"), port=0, open_browser=False, auto_exit=True, ollama=FakeOllama())
        self.app.start()

    def tearDown(self):
        self.app.stop()
        self.dir.cleanup()
        for name, value in self.before.items():
            setattr(web_app, name, value)

    def window(self):
        there = self.app.hub.count()
        line = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=5)
        line.request("GET", f"/api/events?k={self.app.key}")
        reply = line.getresponse()
        self.assertEqual(reply.status, 200)
        self.assertTrue(wait_for(lambda: self.app.hub.count() == there + 1))
        return line, reply

    def goodbye(self):
        call = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=5)
        call.request("POST", "/api/goodbye", body="{}", headers={"X-House-Key": self.app.key})
        self.assertEqual(call.getresponse().status, 200)
        call.close()

    def close(self, window, goodbye):
        if goodbye:
            self.goodbye()
        there = self.app.hub.count()
        window[1].close()
        window[0].close()
        self.assertTrue(wait_for(lambda: self.app.hub.count() == there - 1))

    def test_a_goodbye_ends_the_game(self):
        self.close(self.window(), goodbye=True)
        self.assertTrue(self.app.stopping.wait(3))

    def test_a_reload_doesnt(self):
        self.close(self.window(), goodbye=True)
        again = self.window()
        self.assertFalse(self.app.stopping.wait(.5))
        self.close(again, goodbye=True)
        self.assertTrue(self.app.stopping.wait(3))

    def test_a_reload_after_a_long_wait_doesnt_either(self):
        self.close(self.window(), goodbye=False)
        self.assertFalse(self.app.stopping.wait(.5))
        web_app.CLOSE_GRACE_SECONDS = .5
        self.goodbye()
        self.assertFalse(self.app.stopping.wait(.1), "its few seconds begin with the goodbye")
        again = self.window()
        self.assertFalse(self.app.stopping.wait(.8))
        self.close(again, goodbye=True)
        self.assertTrue(self.app.stopping.wait(3))

    def test_late_news_of_an_old_window(self):
        window = self.window()
        web_app.LOST_GRACE_SECONDS = .1
        self.app.hub.on_change(0)       # two threads tell it, and the older news can come last
        self.assertFalse(self.app.stopping.wait(.5), "a window is open")
        self.close(window, goodbye=True)
        self.assertTrue(self.app.stopping.wait(3))

    def test_two_windows(self):
        first, second = self.window(), self.window()
        self.close(first, goodbye=True)
        self.assertFalse(self.app.stopping.wait(.5))
        self.close(second, goodbye=False)
        self.assertFalse(self.app.stopping.wait(.5), "the goodbye was the other window's")

    def test_a_window_that_goes_without_a_word_is_waited_for(self):
        self.close(self.window(), goodbye=False)
        self.assertFalse(self.app.stopping.wait(.5))
        self.close(self.window(), goodbye=True)
        self.assertTrue(self.app.stopping.wait(3))

    def test_but_not_for_ever(self):
        web_app.LOST_GRACE_SECONDS = .5
        self.close(self.window(), goodbye=False)
        self.assertTrue(self.app.stopping.wait(3))

    def test_the_time_asleep_doesnt_count(self):
        web_app.LOST_GRACE_SECONDS, asleep = 1.0, [0]
        with mock.patch.object(web_app.time, "monotonic", lambda now=time.monotonic: now() + asleep[0]):
            self.close(self.window(), goodbye=False)
            asleep[0] = 3600
            self.assertFalse(self.app.stopping.wait(.4))
            self.assertTrue(self.app.stopping.wait(3))


class ASecondCopy(unittest.TestCase):
    def test_when_the_port_is_taken_a_free_one_is_used(self):
        with tempfile.TemporaryDirectory() as folder:
            first = HouseApp(os.path.join(folder, "a"), port=0, open_browser=False, auto_exit=False, ollama=FakeOllama())
            first.start()
            second = HouseApp(os.path.join(folder, "b"), port=first.port, open_browser=False, auto_exit=False, ollama=FakeOllama())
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
