"""Does a rule fix the desk in general? Whole jobs from the start, on luck that no failure was found with.

Run: python experiments/fixes.py 36
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.agents import Model  # noqa: E402
from rewind.fix import everywhere, rivals  # noqa: E402
from rewind.worlds import Desk  # noqa: E402

RULE = "Before any refund, check days_since_delivery first: over 30 means refund nothing and email the amount 0. Then check opened: false means the full price, true means the price times 0.8."

if __name__ == "__main__":
    runs = int(sys.argv[1])
    show = lambda won: print({k: sum(w) for k, w in won.items()}, "of", len(won["rule"]), flush=True)  # noqa: E731
    out = everywhere(Desk, rivals(Model(), RULE), [Desk.JOBS[i % len(Desk.JOBS)] for i in range(runs)], salt="fresh", watch=show)
    print(json.dumps({"rule": RULE, **out}))
