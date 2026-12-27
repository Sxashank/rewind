"""Explains the first real failures that were collected, and puts them on the shelf for the screen.

Run after collect.py: python experiments/real_failures.py desk 14
They are taken in the order they were recorded, never picked by how they turned out. Failures already on the shelf are skipped, so it can be stopped and started again.
"""
import glob
import os
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind import case, lab  # noqa: E402
from rewind.agents import by_name  # noqa: E402
from rewind.tape import Tape  # noqa: E402

agent, start, seen = by_name("llama3:latest"), time.time(), Counter()
made = unshared = 0
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 14
tapes = [(os.path.basename(p)[:-6], Tape.load(p)) for p in sorted(glob.glob(f"tapes/{sys.argv[1]}-*.jsonl"))]
for name, tape in [(n, t) for n, t in tapes if not t.right][:limit]:
    if name in case.names():
        continue
    tape.agent = agent.name
    f = lab.explain(name, tape, agent, most=16)["finding"]
    tool = tape.steps[f["step"]]["action"]["tool"]
    seen[f["verdict"], f["who"], tool] += 1
    made, unshared = made + f["made"], unshared + f["unshared"]
    print(f"{name} {f['verdict']} step {f['step'] + 1} of {len(tape.steps)}, {tool}, {f['who']}, {f['sure']:.0%} sure, chance at the start {f['chances'][0]:.0%}, {f['futures']} futures, {f['made']} of {f['unshared']} decisions, {time.time() - start:.0f} s", flush=True)
print(dict(seen))
print(f"{made} decisions instead of {unshared}. The model already had {agent.reused / max(1, agent.read):.0%} of what it was sent in memory.")
