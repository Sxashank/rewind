"""Records real runs of a model and proves that each one replays. Nothing is thrown away, right or wrong.

Run: python experiments/collect.py desk 48
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.agents import Model  # noqa: E402
from rewind.proof import certify  # noqa: E402
from rewind.tape import record  # noqa: E402
from rewind.worlds import WORLDS  # noqa: E402

world, runs = WORLDS[sys.argv[1]], int(sys.argv[2])
agent, start, exact, steps, same, right = Model(), time.time(), 0, 0, 0, 0
os.makedirs("tapes", exist_ok=True)
for i in range(runs):
    tape = record(agent, world(world.JOBS[i % len(world.JOBS)]), f"{world.name} {i}")
    proof = certify(tape, agent)
    tape.save(f"tapes/{world.name}-{i:03d}.jsonl")
    exact, steps, same, right = exact + proof["exact"], steps + proof["steps"], same + proof["rebuilt"], right + tape.right
    print(i, "right" if tape.right else "WRONG", "exact" if proof["exact"] else proof, " > ".join(f"{s['action']['tool']}{list(s['action']['args'].values())}" for s in tape.steps), flush=True)
print(f"{world.name}: {right} of {runs} right. {exact} of {runs} tapes replay exactly, {same} of {steps} steps. {agent.calls} model calls in {time.time() - start:.0f} s.")
