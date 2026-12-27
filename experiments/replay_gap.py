"""Why do some replays differ? A guess, tested: the model's saved memory is rebuilt differently.

Each step is asked again with the same words and the same seed in three ways:
  cold     an unrelated question first, so nothing useful is left in memory
  follow   the step before it first, which is how the run was recorded
  again    the very same question twice in a row
The steps are the first difference in every tape that did not replay, and the refund or booking in as many that did.

Run: python experiments/replay_gap.py
"""
import glob
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.agents import Model  # noqa: E402
from rewind.luck import Luck, decides  # noqa: E402
from rewind.proof import certify  # noqa: E402
from rewind.tape import Tape  # noqa: E402

TRIES = 4
model = Model()
tapes = [Tape.load(p) for p in sorted(glob.glob("tapes/*.jsonl"))]
differed, fine = [], []
for tape in tapes:
    first = certify(tape, model)["first_difference"]
    if first is not None:
        differed.append((tape, first))
    else:
        act = [t for t, s in enumerate(tape.steps) if s["action"]["tool"] in ("refund", "book")]
        if act:
            fine.append((tape, act[0]))
print(f"{len(differed)} of {len(tapes)} tapes differ this time", flush=True)


def ask(tape, t):
    return json.dumps(model.act(tape.open().brief(), tape.past(t), Luck(*tape.luck).at(decides(t))), sort_keys=True)


for name, group in (("differed", differed), ("replayed", fine[:len(differed)])):
    steady, matches = Counter(), Counter()
    for tape, t in group:
        recorded = json.dumps(tape.steps[t]["action"], sort_keys=True)
        said = {"cold": [], "follow": [], "again": []}
        for _ in range(TRIES):
            model.ask([{"role": "user", "content": "Reply with an empty JSON object."}], 1)
            said["cold"].append(ask(tape, t))
            said["again"].append(ask(tape, t))
            ask(tape, max(0, t - 1))
            said["follow"].append(ask(tape, t))
        for how, words in said.items():
            steady[how] += len(set(words)) == 1
            matches[how] += sum(w == recorded for w in words)
    print(f"{name}: {len(group)} steps, {TRIES} tries each way")
    for how in ("cold", "follow", "again"):
        print(f"  {how:7s} always the same answer in {steady[how]} of {len(group)}, same as recorded in {matches[how]} of {TRIES * len(group)}", flush=True)
