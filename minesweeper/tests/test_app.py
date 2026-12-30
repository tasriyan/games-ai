"""When the hotel's local server stops: once its window has been closed, and not when the computer goes to sleep."""
import http.client
import os
import re
import tempfile
import threading
import time
import unittest
from unittest import mock

from minesweeper.game.event_dispatcher import EventDispatcher
from minesweeper.game.initialization import initialize_managers
from minesweeper.web import app as web_app

GAME_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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
        silent = mock.patch.object(web_app, "print", create=True)
        silent.start()
        self.addCleanup(silent.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = web_app.HotelApp(EventDispatcher(), *initialize_managers(GAME_DIR, folder.name), folder.name,
                                    port=0, open_browser=False, auto_exit=True)
        self.game = threading.Thread(target=self.app.run, daemon=True)
        self.game.start()
        self.addCleanup(self.ended, 5)
        self.addCleanup(self.app.stopping.set)
        self.assertTrue(soon(lambda: self.app.origins))
        self.port = self.app._httpd.server_address[1]

    def ended(self, seconds) -> bool:
        self.game.join(seconds)
        return not self.game.is_alive()

    def ask(self, method, path) -> int:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request(method, path, headers={"X-Hotel-Key": self.app.key})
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
        self.assertTrue(self.ended(5))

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
        self.assertTrue(self.ended(5))

    def test_but_not_for_ever(self):
        with mock.patch.object(web_app, "LOST_GRACE_SECONDS", .3):
            self.close(self.window(), goodbye=False)
            self.assertTrue(self.ended(5))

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
        with open(os.path.join(web_app.STATIC_DIR, "app.js"), "r", encoding="utf-8") as f:
            said = re.search(r"addEventListener\('pagehide', .*?fetch\('/api/([\w-]+)', \{([^{]*)", f.read(), re.S)
        self.assertEqual(said[1], "goodbye")
        self.assertIn(said[1], self.app.actions)
        self.assertIn("keepalive: true", said[2], "without it the browser drops the goodbye together with the page")


if __name__ == "__main__":
    unittest.main()
