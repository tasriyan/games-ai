"""
Talking to Ollama, with the standard library only.

Two things matter for a chess opponent that has to answer in a few seconds: thinking is switched off,
and a choice comes back as JSON.
"""
import json
import logging
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)

# Which model plays the navy coats when the player has not picked one. In the trials on a chess board
# bonsai chose best from a short slate, gemma was the quickest that read the notes well, and qwen came last.
PREFERRED = ("bonsai", "gemma", "qwen")


class Ollama:
    def __init__(self, base_url: str = "http://127.0.0.1:11434"):
        base_url = str(base_url or "").strip().rstrip("/")
        if not base_url.lower().startswith(("http://", "https://")):
            raise ValueError("The Ollama address must start with http:// or https://")
        self.base_url = base_url

    def models(self, timeout: float = 3.0) -> list:
        """The chat models installed, by name. Models that only make embeddings are left out."""
        with urllib.request.urlopen(self.base_url + "/api/tags", timeout=timeout) as reply:
            listed = (json.loads(reply.read()) or {}).get("models") or []
        names = []
        for model in listed:
            name = str(model.get("name") or "")
            family = str((model.get("details") or {}).get("family") or "").lower()
            if name and "embed" not in name.lower() and "bert" not in family:
                names.append(name)
        return names

    def chat(self, model: str, messages: list, max_tokens: int, temperature: float = 0.7,
             json_reply: bool = False, timeout: float = 30.0) -> str:
        """One answer. messages is a list of (role, content). Raises when Ollama cannot be reached or refuses."""
        body = {
            "model": model,
            "stream": False,
            "think": False,          # a thinking model would spend its whole deadline thinking
            "keep_alive": "30m",     # stay loaded between turns
            "messages": [{"role": role, "content": content} for role, content in messages],
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if json_reply:
            body["format"] = "json"
        request = urllib.request.Request(self.base_url + "/api/chat", data=json.dumps(body).encode("utf-8"),
                                         headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as reply:
                data = json.loads(reply.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            raise RuntimeError(f"Ollama refused ({e.code}): {detail}") from None
        if data.get("error"):
            raise RuntimeError(str(data["error"])[:300])
        return str((data.get("message") or {}).get("content") or "")


def pick_model(installed: list, wanted: str = "") -> str:
    """Which installed model the pond uses: the one the player picked, else the first of bonsai, gemma or qwen, else any."""
    if wanted:
        for candidate in installed:
            if candidate == wanted or candidate == wanted + ":latest" or candidate.split(":")[0] == wanted:
                return candidate
    for family in PREFERRED:
        for candidate in installed:
            if candidate.lower().startswith(family):
                return candidate
    return installed[0] if installed else ""
