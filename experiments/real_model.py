"""Does a real model replay exactly? Records a few runs, then asks for every step again.

Run: python experiments/real_model.py 5
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.model import Model  # noqa: E402
from rewind.noise import Noise  # noqa: E402
from rewind.tape import certify, record  # noqa: E402

agent, t0, total, a, b = Model(), time.time(), 0, 0, 0
for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 5):
    tape = record(agent, Noise(f"real {i}"))
    c = certify(tape, agent)
    total, a, b = total + c["steps"], a + c["rebuilt"], b + c["restored"]
    print("right" if tape.right else "WRONG", c, " > ".join(s["action"]["tool"] + str(list(s["action"]["args"].values())) for s in tape.steps), flush=True)
print(f"{total} steps. Same again when rebuilt: {a}. When restored: {b}. {agent.calls} model calls in {time.time() - t0:.0f} s.")
