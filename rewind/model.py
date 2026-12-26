"""A real language model as the agent, through Ollama on this computer.

The seed for each step comes from the shared luck, so asking again should give the same words.
Whether it really does is measured by `certify`, never assumed.
"""
import json
import urllib.request

from .desk import POLICY  # noqa: F401  (the agent must ask for it; kept here so readers can find it)

RULES = """You are a refund clerk. Do the job one tool call at a time. Reply with one JSON object and nothing else.
Tools:
{"tool":"find_customer","args":{"name":"..."}}
{"tool":"list_orders","args":{"customer":"c0"}}
{"tool":"open_order","args":{"order":"o00"}}
{"tool":"read_policy","args":{}}
{"tool":"refund","args":{"order":"o00","amount":0}}   (can't be undone)
{"tool":"email","args":{"customer":"c0","amount":0}}
{"tool":"finish","args":{}}
Read the policy before refunding. Check the order belongs to the right person. If a tool times out, try it again."""


class Model:
    def __init__(self, name="llama3:latest", heat=0.7, url="http://127.0.0.1:11434"):
        self.name, self.heat, self.url, self.calls = name, heat, url, 0

    def act(self, job, past, step, noise):
        talk = [{"role": "system", "content": RULES}, {"role": "user", "content": f"Refund {job['person']}'s {job['item']} according to policy, email them the amount, then finish."}]
        for action, seen in past:
            talk += [{"role": "assistant", "content": json.dumps(action)}, {"role": "user", "content": seen}]
        body = {"model": self.name, "messages": talk, "stream": False, "format": "json", "options": {"temperature": self.heat, "seed": int(noise.draw(step, "agent") * 2**31), "num_ctx": 4096, "num_predict": 120}}
        req = urllib.request.Request(self.url + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        self.calls += 1
        with urllib.request.urlopen(req, timeout=60) as r:
            text = json.loads(r.read())["message"]["content"]
        try:
            a = json.loads(text)
            args = a.get("args") if isinstance(a.get("args"), dict) else {}
            return {"tool": str(a.get("tool")), "args": args}
        except (ValueError, AttributeError):
            return {"tool": "nonsense", "args": {"text": text[:200]}}
