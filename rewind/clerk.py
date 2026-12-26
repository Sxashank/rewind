"""A stand-in agent whose mistakes are known, so the method can be checked against the truth.

It reads only what an agent would see (the job and past steps) and slips with set chances.
"""
import json

SLIP = {"person": 0.22, "notice": 0.5, "policy": 0.15, "sum": 0.1, "retry": 0.95}


class Clerk:
    def __init__(self, slip=None):
        self.p = {**SLIP, **(slip or {})}

    def act(self, job, past, step, noise):
        did = [(a["tool"], a.get("args", {}), o) for a, o in past if not o.startswith("Error")]
        luck = lambda who: noise.draw(step, "agent " + who)  # noqa: E731
        do = lambda tool, **args: {"tool": tool, "args": args}  # noqa: E731
        if past and past[-1][1].startswith("Error") and luck("retry") < self.p["retry"]:
            return past[-1][0]
        seen = {t: (a, o) for t, a, o in did}
        if "find_customer" not in seen:
            return do("find_customer", name=job["person"].split()[0])
        people = json.loads(seen["find_customer"][1])
        if "list_orders" not in seen:
            others = [v for k, v in people.items() if k != job["person"]]
            wrong = others and luck("person") < self.p["person"]
            return do("list_orders", customer=others[0] if wrong else people[job["person"]])
        who, orders = seen["list_orders"][0]["customer"], json.loads(seen["list_orders"][1])
        order = next((k for k, v in orders.items() if v == job["item"]), next(iter(orders)))
        if "open_order" not in seen or seen["open_order"][0]["order"] != order:
            if who != people[job["person"]] and "open_order" not in seen and luck("notice") < self.p["notice"]:
                return do("list_orders", customer=people[job["person"]])
            return do("open_order", order=order)
        if "read_policy" not in seen and "refund" not in seen and luck("policy") >= self.p["policy"]:
            return do("read_policy")
        o = json.loads(seen["open_order"][1])
        if "refund" not in seen:
            right = o["price"] * (0.8 if o["opened"] else 1)
            amount = o["price"] if "read_policy" not in seen else right
            if "read_policy" in seen and luck("sum") < self.p["sum"]:
                amount = o["price"] * 0.2
            return do("refund", order=order, amount=amount)
        if "email" not in seen:
            return do("email", customer=who, amount=seen["refund"][0]["amount"])
        return do("finish")
