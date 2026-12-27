"""Two ideas for a fix, each tried on 48 whole jobs with luck that nothing else has used.

Each was written down here before it ran. The bar is 5% divided by the number of ideas tried in that world,
so trying many things doesn't make luck look like a fix.

The diary rule won its first 48 jobs, but a repeat on 24 more could not tell it from the placebo. So it gets one
last test on 96 new jobs, planned before it ran, and that result is the one we report.

Run: python experiments/ideas.py diary 48
     python experiments/ideas.py diary 96 final
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.agents import Model  # noqa: E402
from rewind.fix import everywhere, rivals  # noqa: E402
from rewind.worlds import WORLDS  # noqa: E402

IDEAS = {
    # Rewind named a step in 4 of the first 6 diary failures. All 4 were a booking made before every diary was read.
    "diary": (1, "Read the diaries of Asha, Dev and Meera, all three, before you book anything."),
    # The two rules in fixes.py said what to check, and lost. The reply format left the model no room to think,
    # so this asks for its reasoning and says nothing about refunds. It is the third idea for the desk.
    "desk": (3, 'Start every JSON object with a "why" key, before "tool": one short sentence that uses the facts you have seen so far to decide this step, including any sum you need.'),
}

name, runs, again = sys.argv[1], int(sys.argv[2]), " ".join(sys.argv[3:])
world, (tried, rule), wins = WORLDS[name], IDEAS[name], {}


def watch(won):
    wins.update(won)
    print(len(won["rule"]), {k: sum(w) for k, w in won.items()}, flush=True)


out = everywhere(world, rivals(Model(), rule), [world.JOBS[i % len(world.JOBS)] for i in range(runs)], salt=f"idea {name} {again}".strip(), watch=watch)
print(f"\n{rule}")
for rival in ("none", "placebo"):
    r = out[rival]
    print(f"against {rival} ({out['right'][rival]} right, the rule {out['right']['rule']}, of {runs}): fixed {r['fixed']}, broke {r['broke']}, by luck {r['luck']:.2g}")
print("It works." if all(out[r]["fixed"] > out[r]["broke"] and out[r]["luck"] < 0.05 / tried for r in ("none", "placebo")) else "Not proven.")
for k, job in enumerate(world.JOBS):
    print(f"  {', '.join(map(str, job.values()))}:", {who: sum(w[k::len(world.JOBS)]) for who, w in wins.items()})
