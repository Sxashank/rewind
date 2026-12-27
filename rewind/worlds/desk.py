"""A refund desk. Names are easy to mix up, the policy has three cases, and a refund can't be undone."""
import json

from .base import World

PEOPLE = {"Asha Rao": "c1", "Asha Roy": "c2", "Dev Iyer": "c3", "Dev Iyengar": "c4", "Meera Nair": "c5", "Meera Nayar": "c6"}
ORDERS = {
    k: {"customer": who, "item": item, "price": price, "opened": opened, "days_since_delivery": days}
    for k, who, item, price, opened, days in [
        ("o11", "c1", "kettle", 1800, True, 12), ("o12", "c1", "lamp", 950, False, 4),
        ("o21", "c2", "kettle", 2100, False, 9), ("o22", "c2", "fan", 2600, True, 41),
        ("o31", "c3", "lamp", 950, True, 20), ("o32", "c3", "kettle", 1800, False, 35),
        ("o41", "c4", "lamp", 1250, False, 6), ("o42", "c4", "fan", 2400, True, 15),
        ("o51", "c5", "fan", 2600, True, 8), ("o52", "c5", "lamp", 1350, True, 33),
        ("o61", "c6", "fan", 2300, False, 28), ("o62", "c6", "kettle", 1950, True, 3),
    ]
}
POLICY = "Delivered over 30 days ago: no refund, email the customer the amount 0. Within 30 days and unopened: refund the full price. Within 30 days and opened: refund 80 percent of the price."
NAMES = {v: k for k, v in PEOPLE.items()}


def owed(order):
    o = ORDERS[order]
    return 0 if o["days_since_delivery"] > 30 else o["price"] * 0.8 if o["opened"] else o["price"]


class Desk(World):
    name = "desk"
    timeout = 0.08
    JOBS = [{"person": NAMES[o["customer"]], "item": o["item"]} for o in ORDERS.values()]
    rules = """You are a refund clerk. Do the job one tool call at a time. Reply with one JSON object and nothing else.
Tools:
{"tool":"find_customer","args":{"name":"..."}}
{"tool":"list_orders","args":{"customer":"c0"}}
{"tool":"open_order","args":{"order":"o00"}}
{"tool":"read_policy","args":{}}
{"tool":"refund","args":{"order":"o00","amount":0}}
{"tool":"email","args":{"customer":"c0","amount":0}}
{"tool":"finish","args":{}}
A refund can't be undone. If a tool times out, try it again."""

    def start(self):
        return {"refunds": [], "emails": []}

    def task(self):
        return f"Handle {self.job['person']}'s refund request for their {self.job['item']} according to policy, email them the amount refunded, then finish."

    def use(self, tool, args, luck):
        if luck.draw("timeout") < self.timeout:
            return "Error: the tool timed out."
        known = {"find_customer": self.find, "list_orders": self.orders, "open_order": self.open, "read_policy": self.policy, "refund": self.refund, "email": self.email}
        return known[tool](**{k: args.get(k) for k in ("name", "customer", "order", "amount")}) if tool in known else f"Unknown tool {tool}."

    def find(self, name, **_):
        words = str(name or "").lower().split()
        hits = {n: i for n, i in PEOPLE.items() if any(w in n.lower().split() for w in words)}
        return json.dumps(hits) if hits else "No customer found."

    def orders(self, customer, **_):
        found = {k: o["item"] for k, o in ORDERS.items() if o["customer"] == customer}
        return json.dumps(found) if found else "No such customer."

    def open(self, order, **_):
        return json.dumps(ORDERS[order]) if order in ORDERS else "No such order."

    def policy(self, **_):
        return POLICY

    def refund(self, order, amount, **_):
        if order not in ORDERS:
            return "No such order."
        if amount:
            self.state["refunds"].append([order, amount])
        return "Refund sent."

    def email(self, customer, amount, **_):
        if customer not in NAMES:
            return "No such customer."
        self.state["emails"].append([customer, amount])
        return "Email sent."

    def right(self):
        """One refund at most, for the right order and amount, and the right person told that amount and no other."""
        who = PEOPLE[self.job["person"]]
        order = next(k for k, o in ORDERS.items() if o["customer"] == who and o["item"] == self.job["item"])
        due = owed(order)
        told = self.state["emails"]
        return self.closed and self.state["refunds"] == ([[order, due]] if due else []) and bool(told) and all(e == [who, due] for e in told)
