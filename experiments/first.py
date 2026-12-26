"""Does sharing luck find the step to blame with fewer re-runs, and what does forking save?

The agent's slip chances are known, so a very long estimate (2,000 futures per step) stands in for the truth.
Failures whose top two steps are nearly tied have no single right answer and are counted separately.
Run: python experiments/first.py
"""
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.blame import decisive, drops  # noqa: E402
from rewind.clerk import Clerk  # noqa: E402
from rewind.noise import Noise  # noqa: E402
from rewind.tape import certify, record  # noqa: E402

RUNS = 300
TRIES = (2, 4, 8, 16, 32)


# The same desk, with two kinds of bad day
DAYS = {"mistakes near the end": {}, "mistakes near the start": {"person": 0.35, "notice": 0.1, "policy": 0.04, "sum": 0.03}}


def one(job):
    i, day = job
    agent = Clerk(DAYS[day])
    tape = record(agent, Noise(f"run {i}"))
    if tape.right:
        return None
    truth = drops(tape, agent, 1500, salt="truth")
    best = decisive(truth)
    gap = truth[best] - sorted(truth)[-2]
    row = {"exact": certify(tape, agent)["exact"], "gap": gap, "steps": len(tape.steps), "last": len(tape.steps) - 1 == best, "tool": tape.steps[best]["action"]["tool"], "hit": {}, "err": {}, "work": {}}
    act = next((k for k, s in enumerate(tape.steps) if s["action"]["tool"] == "refund"), len(tape.steps) - 1)
    row["harm"] = act == best
    for shared in (True, False):
        for k in TRIES:
            hits = err = 0
            for r in range(5):
                d = drops(tape, agent, k, shared=shared, salt=f"try {r}")
                hits += decisive(d) == best
                err += sum((a - b) ** 2 for a, b in zip(d, truth)) / len(d)
            row["hit"][shared, k], row["err"][shared, k] = hits / 5, err / 5
    for fork in (True, False):
        c = [0]
        drops(tape, agent, 8, fork=fork, count=c)
        row["work"][fork] = c[0]
    return row


def main():
    with ProcessPoolExecutor(max_workers=10) as pool:
        for day in DAYS:
            report(day, [r for r in pool.map(one, [(i, day) for i in range(RUNS)], chunksize=5) if r])


def report(day, rows):
    clear = [r for r in rows if r["gap"] >= 0.1]
    mean = lambda f, l: sum(map(f, l)) / len(l)  # noqa: E731

    def span(f, l):
        rnd = random.Random(0)
        b = sorted(mean(f, rnd.choices(l, k=len(l))) for _ in range(1000))
        return f"{100 * mean(f, l):5.1f}% ({100 * b[25]:.0f} to {100 * b[974]:.0f})"
    print(f"\n{day.upper()}\n{RUNS} runs, {len(rows)} failed, {len(clear)} with one clearly decisive step. All replays exact: {all(r['exact'] for r in rows)}. Average {mean(lambda r: r['steps'], rows):.1f} steps.")
    print(f"Guess the last step:       {span(lambda r: r['last'], clear)}")
    print(f"Guess the harmful action:  {span(lambda r: r['harm'], clear)}")
    for k in TRIES:
        print(f"{k:3d} futures per step:  shared luck {span(lambda r: r['hit'][True, k], clear)}   separate luck {span(lambda r: r['hit'][False, k], clear)}   error {mean(lambda r: r['err'][True, k], rows):.4f} against {mean(lambda r: r['err'][False, k], rows):.4f}")
    print(f"Steps executed for 8 futures per step: forking {mean(lambda r: r['work'][True], rows):.0f}, starting over {mean(lambda r: r['work'][False], rows):.0f}")


if __name__ == "__main__":
    main()
