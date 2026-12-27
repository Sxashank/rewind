"""Does making the model give its reason first fix the desk?

The two rules in fixes.py told the model what to check, and lost. This one tells it nothing about refunds. It
asks for one sentence of reasoning before each action, since the reply format left no room to think.
It was written before this ran, on luck that nothing else has used. It is the third idea tried on this desk,
so it has to clear 5% / 3.

Run: python experiments/explain_first.py 48
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.agents import Model  # noqa: E402
from rewind.fix import everywhere, rivals  # noqa: E402
from rewind.worlds import Desk  # noqa: E402

RULE = 'Start every JSON object with a "why" key, before "tool": one short sentence that uses the facts you have seen so far to decide this step, including any sum you need.'

runs = int(sys.argv[1])
wins = {}


def watch(won):
    wins.update(won)
    print(len(won["rule"]), {k: sum(w) for k, w in won.items()}, flush=True)


out = everywhere(Desk, rivals(Model(), RULE), [Desk.JOBS[i % len(Desk.JOBS)] for i in range(runs)], salt="explain first", watch=watch)
for rival in ("none", "placebo"):
    print(f"against {rival} ({out['right'][rival]} right, the rule {out['right']['rule']}, of {runs}): fixed {out[rival]['fixed']}, broke {out[rival]['broke']}, by luck {out[rival]['luck']:.2g}")
print("It works." if all(out[r]["fixed"] > out[r]["broke"] and out[r]["luck"] < 0.05 / 3 for r in ("none", "placebo")) else "Not proven.")
for k, job in enumerate(Desk.JOBS):
    print(f"  {job['person']}, {job['item']}:", {name: sum(w[k::len(Desk.JOBS)]) for name, w in wins.items()})
