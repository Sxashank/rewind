"""A real language model as the agent, through Ollama on this computer.

Each step's seed comes from the shared luck, so asking again should give the same words. Whether it really
does is measured by `proof.certify`, never assumed.
"""
import json
import urllib.error
import urllib.request

URL = "http://127.0.0.1:11434"


class Model:
    def __init__(self, name="llama3:latest", heat=0.7, rule="", url=URL):
        self.name, self.heat, self.rule, self.url = name, heat, rule, url
        self.calls = self.seconds = 0
        self.read = self.reused = 0  # words of the conversation sent, and how many the model still had in memory

    def with_rule(self, rule):
        """The same model, told one more thing."""
        return Model(self.name, self.heat, rule, self.url)

    def act(self, brief, past, luck):
        rules = brief["rules"] + ("\n" + self.rule if self.rule else "")
        talk = [{"role": "system", "content": rules}, {"role": "user", "content": brief["task"]}]
        for action, seen in past:
            talk += [{"role": "assistant", "content": json.dumps(action)}, {"role": "user", "content": seen}]
        return read(self.ask(talk, int(luck.draw("words") * 2**31)))

    def ask(self, talk, seed):
        options = {"temperature": self.heat, "seed": seed, "num_ctx": 4096, "num_predict": 120}
        body = {"model": self.name, "messages": talk, "stream": False, "format": "json", "keep_alive": "30m", "options": options}
        req = urllib.request.Request(self.url + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            reply = json.loads(r.read())
        self.calls += 1
        self.seconds += reply.get("total_duration", 0) / 1e9
        self.read += reply.get("prompt_eval_count", 0)
        self.reused += reply.get("prompt_eval_cached_count", 0)
        return reply["message"]["content"]


def read(text):
    """The first tool call in the reply. Anything else becomes a step that fails in plain sight."""
    try:
        said = json.loads(text)
        args = said.get("args")
        return {"tool": str(said["tool"]), "args": args if isinstance(args, dict) else {}}
    except (ValueError, AttributeError, KeyError):
        return {"tool": "nonsense", "args": {"text": text[:200]}}


def ready(url=URL):
    """The models this computer can run now, or an empty list."""
    try:
        with urllib.request.urlopen(url + "/api/tags", timeout=2) as r:
            return [m["name"] for m in json.loads(r.read())["models"]]
    except (urllib.error.URLError, OSError, ValueError):
        return []
