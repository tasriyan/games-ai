"""Stand-ins for the tests: an Ollama that answers what it is told to, and a clock that moves when told to."""
import time


class FakeOllama:
    def __init__(self, replies=None, models=("qwen3:8b", "gemma3:4b", "bonsai-2:9b", "llama3.2:latest"), delay=0.0, down=False, broken=False):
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


def option(san="Nf6", note="brings a knight out to f6", moment="quiet", piece="", strongest=False):
    return {"san": san, "note": note, "moment": moment, "piece": piece, "strongest": strongest}


def slate():
    """A quiet turn: three moves, the second of them the rules' strongest."""
    return [option(), option("d5", "pushes a pawn to d5", strongest=True), option("Be7", "brings a bishop out to e7")]


def record(who="nils", result="won", how=None, level=0, plies=40):
    how = how or {"won": "mate", "lost": "mate", "draw": "stalemate"}[result]
    return {"who": who, "result": result, "how": how, "level": level, "moves": (["e2e4", "e7e5", "g1f3", "b8c6"] * 200)[:plies]}
