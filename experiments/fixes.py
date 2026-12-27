"""Does a rule fix the desk in general? Whole jobs from the start, on luck that no failure was found with.

Both rules were written before this ran, and both are reported. Two rules means two chances to be lucky, so
each has to clear 2.5% instead of 5%, against no rule and against the placebo.

Run: python experiments/fixes.py 48
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.agents import Model  # noqa: E402
from rewind.fix import PLACEBO, verdict  # noqa: E402
from rewind.tape import record  # noqa: E402
from rewind.worlds import Desk  # noqa: E402

RULES = {
    "dates": "Before any refund, check days_since_delivery first: over 30 means refund nothing and email the amount 0. Then check opened: false means the full price, true means the price times 0.8.",
    "item": "Before any refund, check that the item in the order you opened is the item the customer asked about. If it is a different item, open the right order first.",
}
BAR = 0.05 / len(RULES)

model, runs = Model(), int(sys.argv[1])
agents = {"none": model, "placebo": model.with_rule(PLACEBO), **{name: model.with_rule(rule) for name, rule in RULES.items()}}
won = {name: [] for name in agents}
for i in range(runs):
    for name, agent in agents.items():
        won[name].append(record(agent, Desk(Desk.JOBS[i % len(Desk.JOBS)]), f"fresh/{i}").right)
    print(i + 1, {name: sum(w) for name, w in won.items()}, flush=True)

for name in RULES:
    out = verdict({"none": won["none"], "placebo": won["placebo"], "rule": won[name]})
    works = all(out[r]["fixed"] > out[r]["broke"] and out[r]["luck"] < BAR for r in ("none", "placebo"))
    print(f"\n{name}: {out['right']['rule']} of {runs}. {'It works.' if works else 'Not proven.'}")
    for rival in ("none", "placebo"):
        r = out[rival]
        print(f"  against {rival} ({out['right'][rival]} right): fixed {r['fixed']}, broke {r['broke']}, by luck {r['luck']:.4f}")

print("\nRight by job, out of", runs // len(Desk.JOBS))
for k, job in enumerate(Desk.JOBS):
    print(f"  {job['person']}, {job['item']}:", {name: sum(w[k::len(Desk.JOBS)]) for name, w in won.items()})
