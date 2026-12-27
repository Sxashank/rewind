"""Puts two stand-in examples on the shelf: one where the agent lost the task, and one where a tool did.

Run: python experiments/examples.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind import lab  # noqa: E402
from rewind.agents import Clerk  # noqa: E402
from rewind.blame import investigate  # noqa: E402
from rewind.tape import record  # noqa: E402
from rewind.worlds import Desk  # noqa: E402



def carried_on(tape):
    """Whether the agent ignored a tool that had failed. Without this, a tool is hardly ever to blame."""
    return any(s["seen"].startswith("Error") and s["action"] != after["action"] for s, after in zip(tape.steps, tape.steps[1:]))


agent, wanted = Clerk(), {"agent", "tool"}
for i in range(2000):
    tape = record(agent, Desk(Desk.JOBS[i % len(Desk.JOBS)]), f"example {i}")
    if tape.right or ("tool" if carried_on(tape) else "agent") not in wanted:
        continue
    finding = investigate(tape, agent)
    if finding.verdict == "found" and finding.who in wanted:
        wanted.remove(finding.who)
        lab.explain(f"example-{finding.who}", tape, agent)
        print(f"run {i}: the {finding.who} lost it at step {finding.step + 1}", flush=True)
    if not wanted:
        break
