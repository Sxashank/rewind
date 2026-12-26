"""A small refund desk: the world the first agents work in.

Tools can time out at random, refunds can't be undone, and a checker decides whether the job was done right.
"""
import copy
import hashlib
import json

PEOPLE = {"Asha Rao": "c1", "Asha Roy": "c2", "Dev Iyer": "c3"}
ORDERS = {
    "o11": {"who": "c1", "item": "kettle", "price": 1800, "opened": True}, "o12": {"who": "c1", "item": "lamp", "price": 950, "opened": False},
    "o21": {"who": "c2", "item": "kettle", "price": 2100, "opened": False}, "o31": {"who": "c3", "item": "lamp", "price": 950, "opened": True},
}
POLICY = "Unopened items: full refund. Opened items: refund 80 percent."
TIMEOUT = 0.08


class Desk:
    def __init__(self, person="Asha Rao", item="kettle"):
        self.state = {"job": {"person": person, "item": item}, "refunds": [], "emails": [], "closed": False}

    def task(self):
        j = self.state["job"]
        return f"Refund {j['person']}'s {j['item']} according to policy, email them the amount, then finish."

    def run(self, action, step, noise):
        tool, a, s = action["tool"], action.get("args", {}), self.state
        if tool != "finish" and noise.draw(step, "timeout") < TIMEOUT:
            return "Error: the tool timed out."
        if tool == "find_customer":
            q = a.get("name", "").lower()
            hits = {n: i for n, i in PEOPLE.items() if all(w in n.lower() for w in q.split())}
            return json.dumps(hits) if hits else "No customer found."
        if tool == "list_orders":
            return json.dumps({k: v["item"] for k, v in ORDERS.items() if v["who"] == a.get("customer")}) or "{}"
        if tool == "open_order":
            o = ORDERS.get(a.get("order"))
            return json.dumps(o) if o else "No such order."
        if tool == "read_policy":
            return POLICY
        if tool == "refund":
            if a.get("order") not in ORDERS:
                return "No such order."
            s["refunds"].append([a["order"], a.get("amount")])
            return "Refund sent. This can't be undone."
        if tool == "email":
            s["emails"].append([a.get("customer"), a.get("amount")])
            return "Email sent."
        if tool == "finish":
            s["closed"] = True
            return "Closed."
        return f"Unknown tool {tool}."

    def right(self):
        """Exactly one refund, for the right order and amount, and an email with the same amount."""
        j, s = self.state["job"], self.state
        who = PEOPLE[j["person"]]
        want = next(k for k, v in ORDERS.items() if v["who"] == who and v["item"] == j["item"])
        amount = ORDERS[want]["price"] * (0.8 if ORDERS[want]["opened"] else 1)
        return s["closed"] and s["refunds"] == [[want, amount]] and [who, amount] in s["emails"]

    def save(self):
        return copy.deepcopy(self.state)

    @classmethod
    def load(cls, state):
        d = cls()
        d.state = copy.deepcopy(state)
        return d

    def mark(self):
        """A fingerprint of everything the world remembers."""
        return hashlib.sha256(json.dumps(self.state, sort_keys=True).encode()).hexdigest()[:16]
