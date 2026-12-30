"""Stand-ins for the tests: an Ollama that answers what it is told to, a clock that moves when told to, and dice that fall as wanted."""
import json
import re
import threading
import time


def job_of(messages) -> str:
    """Which of the keeper's jobs a question to the model is."""
    system = messages[0][1]
    for name, mark in (("blame", "choose somebody else to pass your guest off as"), ("right", "has just proved it"), ("first", "You will be told what your answer is"),
                       ("aside", "They have just touched something"), ("chat", "called something up the pipe"), ("read", "Sort what the visitor said")):
        if mark in system:
            return name
    return "wake"


def key_word(messages) -> str:
    text = messages[-1][1]
    word = text[text.rindex("The key word is ") + 16:].strip().rstrip(".")
    seat = re.search(rf"my guest sat (\w+ the {word})", text)
    return seat.group(1) if seat else word


class FakeOllama:
    """Answers every job sensibly unless told otherwise. replies: by job, a list of texts, or a function of the messages."""

    def __init__(self, models=("gemma3:4b", "qwen3:8b", "bonsai-2:9b"), delay=0.0, down=False, broken=False, **replies):
        self.installed, self.delay, self.down, self.broken = list(models), delay, down, broken
        self.replies = {k: list(v) if isinstance(v, (list, tuple)) else v for k, v in replies.items()}
        self.asked, self.woken, self._lock, self._n = [], [], threading.Lock(), 0
        self.at_once, self.most_at_once = 0, 0

    def models(self, timeout=3.0):
        if self.down:
            raise OSError("[WinError 10061] No connection could be made to 127.0.0.1:11434")
        return list(self.installed)

    def chat(self, model, messages, max_tokens, temperature=.9, json_reply=True, timeout=30.0):
        if self.down:
            raise OSError("[WinError 10061] No connection could be made to 127.0.0.1:11434")
        if max_tokens == 1:
            self.woken.append(model)
            return "Hi"
        job = job_of(messages)
        with self._lock:
            self.asked.append((job, messages))
            self._n += 1
            n = self._n
            self.at_once += 1
            self.most_at_once = max(self.at_once, self.most_at_once)
        try:
            if self.delay:
                time.sleep(self.delay)
            if self.broken:
                raise RuntimeError("Ollama refused (500): out of memory")
            ready = self.replies.get(job)
            if callable(ready):
                return ready(messages)
            if ready:
                return ready.pop(0)
            return self.sensible(job, messages, n)
        finally:
            with self._lock:
                self.at_once -= 1

    @staticmethod
    def sensible(job, messages, n):
        odd = "".join("abcdefghij"[int(c)] for c in str(n))         # so that no two lines are alike, not even for a few words in a row
        if job in ("first", "right"):
            return json.dumps({"answer": f"The model says {key_word(messages)}.", "remark": f"I dare say {odd}."})
        if job in ("aside", "chat"):
            return json.dumps({"say": f"Kindly leave that {odd}."})
        return json.dumps({"blame": "A"} if job == "blame" else {"about": "E"})

    def jobs(self, name=None):
        return [j for j, _ in self.asked if name in (None, j)]


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Prefs:
    def __init__(self, **values):
        self.values = {"model": True, "model_name": "", **values}

    def get(self, key):
        return self.values[key]

    def update(self, changes):
        self.values.update(changes)


def wait_for(what, seconds=3.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if what():
            return True
        time.sleep(.005)
    return False
