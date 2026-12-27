"""A stand-in agent for the desk whose slips have known chances, so the method can be checked against the truth.

It reads only what a real agent would see: the brief and the past steps.
"""
import json

SLIPS = {
    "person": 0.22,   # picks the wrong one of two similar names
    "notice": 0.5,    # ...and catches it when the orders come back
    "policy": 0.15,   # skips the policy and refunds the full price
    "sum": 0.1,       # misreads 80 percent as 20
    "retry": 0.95,    # tries again after a timeout, instead of carrying on as if it had worked
}


def call(tool, **args):
    return {"tool": tool, "args": args}


class Clerk:
    name = "stand-in"

    def __init__(self, **slips):
        self.p = {**SLIPS, **slips}

    def act(self, brief, past, luck):
        job, slips = brief["job"], lambda what: luck.draw(what) < self.p[what]
        done = {}
        for action, seen in past:
            if not seen.startswith("Error"):
                done[action["tool"]] = (action["args"], seen)
        if past and past[-1][1].startswith("Error"):
            action = past[-1][0]
            if slips("retry") or action["tool"] not in ("refund", "email"):
                return action
            done[action["tool"]] = (action["args"], "")
        if "find_customer" not in done:
            return call("find_customer", name=job["person"])
        people = json.loads(done["find_customer"][1])
        right = people[job["person"]]
        if "list_orders" not in done:
            other = next(i for n, i in people.items() if n != job["person"])
            return call("list_orders", customer=other if slips("person") else right)
        who, orders = done["list_orders"][0]["customer"], json.loads(done["list_orders"][1])
        if "open_order" not in done:
            if who != right and slips("notice"):
                return call("list_orders", customer=right)
            return call("open_order", order=next((k for k, item in orders.items() if item == job["item"]), next(iter(orders))))
        order, o = done["open_order"][0]["order"], json.loads(done["open_order"][1])
        if "refund" not in done and "email" not in done:
            if "read_policy" not in done and not slips("policy"):
                return call("read_policy")
            due = o["price"]
            if "read_policy" in done:
                due = 0 if o["days_since_delivery"] > 30 else o["price"] * (0.2 if slips("sum") else 0.8) if o["opened"] else o["price"]
            return call("refund", order=order, amount=due) if due else call("email", customer=who, amount=0)
        if "email" not in done:
            return call("email", customer=who, amount=done["refund"][0]["amount"])
        return call("finish")
