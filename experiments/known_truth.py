"""Is the blame right? Checked on an agent whose slips have known chances.

The truth for each failure is the biggest drop measured with 600 futures. Failures whose two biggest drops are
within 0.1 of each other have no single right answer, so they are left out of the accuracy, but they stay in
the check of whether "90% sure" can be trusted.

Run: python experiments/known_truth.py
"""
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.agents import Clerk  # noqa: E402
from rewind.blame import investigate, judge  # noqa: E402
from rewind.futures import Futures  # noqa: E402
from rewind.proof import certify  # noqa: E402
from rewind.tape import record  # noqa: E402
from rewind.worlds import Desk  # noqa: E402

RUNS, TRUTH, FIXED = 360, 600, 8
DAYS = {
    "Slips near the end": {},
    "Slips near the start": {"person": 0.35, "notice": 0.1, "policy": 0.04, "sum": 0.03},
    "Tools that fail, and an agent that carries on": {"retry": 0.3, "person": 0.1, "policy": 0.05, "sum": 0.05},
}


def one(work):
    i, day = work
    agent = Clerk(**DAYS[day])
    tape = record(agent, Desk(Desk.JOBS[i % len(Desk.JOBS)]), f"{day} {i}")
    if tape.right:
        return None
    futures = Futures(tape, agent, "truth")
    truth = judge(tape, [futures.column(j) for j in range(TRUTH)])
    drops = [a - b for a, b in zip(truth.chances, truth.chances[1:])]
    top, second = sorted(drops)[:-3:-1]
    row = {"exact": certify(tape, agent)["exact"], "clear": top - second >= 0.1, "tool": truth.who == "tool"}
    for name, kind in (("separate luck", {"share": False}), ("shared luck", {"merge": False}), ("shared luck, merged", {})):
        f = investigate(tape, agent, most=FIXED, fewest=FIXED, sure=2, **kind)
        row[name] = (f.moment == truth.moment, f.made)
    f = investigate(tape, agent)
    row["stops when sure"] = (f.moment == truth.moment, f.made)
    # Naming a moment that is nearly as bad as the worst is not a mistake, so near ties count as right here
    row["said"], row["said right"] = f.verdict == "found", drops[f.moment] >= top - 0.02
    tools = [s["action"]["tool"] for s in tape.steps]
    harmful = tools.index("refund") if "refund" in tools else tools.index("email")
    row["blame the refund"] = (truth.step == harmful and truth.who == "agent", 0)
    return row


def share(values):
    values, rnd = list(values), random.Random(0)
    if not values:
        return "none"
    spread = sorted(sum(rnd.choices(values, k=len(values))) / len(values) for _ in range(1000))
    return f"{100 * sum(values) / len(values):5.1f}% ({100 * spread[25]:.0f} to {100 * spread[974]:.0f})"


def main():
    with ProcessPoolExecutor(max_workers=6) as pool:
        for day in DAYS:
            rows = [r for r in pool.map(one, [(i, day) for i in range(RUNS)], chunksize=4) if r]
            clear, said = [r for r in rows if r["clear"]], [r for r in rows if r["said"]]
            print(f"\n{day}\n{RUNS} runs, {len(rows)} failed, {len(clear)} with one clear cause, {sum(r['tool'] for r in clear)} of those a tool's fault. All replays exact: {all(r['exact'] for r in rows)}.")
            for name in ("blame the refund", "separate luck", "shared luck", "shared luck, merged", "stops when sure"):
                print(f"  {name:22s} right {share(r[name][0] for r in clear):22s} decisions made {sum(r[name][1] for r in clear) / len(clear):6.0f}")
            print(f"  Named a moment in {len(said)} of {len(rows)}. Right when it did: {share(r['said right'] for r in said)}", flush=True)


if __name__ == "__main__":
    main()
