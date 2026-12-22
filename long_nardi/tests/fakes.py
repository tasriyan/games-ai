"""Stand-ins for the tests: an Ollama that answers what it is told to, and a clock that moves when told to."""
import time


class FakeOllama:
    def __init__(self, replies=None, models=("qwen3:8b", "llama3.2:latest"), delay=0.0, down=False, broken=False):
        self.replies = list(replies or [])
        self.installed = list(models)
        self.delay = delay          # seconds a real answer takes
        self.down = down            # nothing is listening
        self.broken = broken        # listening, but every answer fails
        self.asked = []             # every real question: (model, messages, max_tokens, json_reply)
        self.woken = []             # the models that were loaded

    def models(self, timeout: float = 3.0) -> list:
        if self.down:
            raise OSError("[WinError 10061] No connection could be made to 127.0.0.1:11434")
        return list(self.installed)

    def chat(self, model, messages, max_tokens, temperature=0.7, json_reply=False, timeout=30.0) -> str:
        if self.down:
            raise OSError("[WinError 10061] No connection could be made to 127.0.0.1:11434")
        if max_tokens == 1:
            self.woken.append(model)
            return "Hi"
        self.asked.append((model, messages, max_tokens, json_reply))
        if self.delay:
            time.sleep(self.delay)
        if self.broken:
            raise RuntimeError("Ollama refused (500): out of memory")
        reply = self.replies.pop(0) if self.replies else '{"move": "A", "say": ""}'
        return reply(messages) if callable(reply) else reply


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def option(moment="quiet", moves="13→16, 16→21", notes="a bird leaves the loft, 12 still there; takes a new roof", n=0, head=12, call="Panj-se"):
    return {"moves": moves, "notes": notes, "moment": moment, "n": n, "head": head, "call": call}


def record(who="tamar", won=True, mars=False, roll="Shesh-besh"):
    land = [0] * 25
    for roof, times in ((2, 3), (5, 9), (8, 4), (14, 6), (20, 7)):
        land[roof] = times
    hers = [False] * 25
    hers[4] = hers[17] = True
    return {"who": who, "won": won, "mars": mars, "margin": 0.25, "land": land, "hers": hers, "roll": roll}
