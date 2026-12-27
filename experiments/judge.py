"""Is replaying better than asking an AI which step went wrong?

The judge is Llama 3 at its most careful (temperature 0). It reads the whole run, is told that the job failed,
and names one step. Both are checked against failures of the stand-in agent, where the cause can be measured.
The truth is the biggest drop with 400 futures, on luck that Rewind's own answer never sees.

Run: python experiments/judge.py 25
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from known_truth import DAYS, share  # noqa: E402
from rewind.agents import Clerk, Model  # noqa: E402
from rewind.blame import investigate, judge  # noqa: E402
from rewind.fix import by_luck  # noqa: E402
from rewind.futures import Futures  # noqa: E402
from rewind.tape import record  # noqa: E402
from rewind.worlds import Desk  # noqa: E402

ASK = """An AI agent failed the job below. Read every step and decide which single step is most to blame: the one where the job was really lost.
The agent's instructions:
{rules}

The job: {task}

{steps}

The result was wrong. Reply with one JSON object and nothing else: {{"why": "one sentence", "step": the step's number}}"""


def failure(work):
    """One failure with a clear cause, or None."""
    i, day = work
    agent = Clerk(**DAYS[day])
    tape = record(agent, Desk(Desk.JOBS[i % len(Desk.JOBS)]), f"judge {day} {i}")
    if tape.right:
        return None
    futures = Futures(tape, agent, "truth")
    truth = judge(tape, [futures.column(j) for j in range(400)])
    drops = sorted((a - b for a, b in zip(truth.chances, truth.chances[1:])), reverse=True)
    if drops[0] - drops[1] < 0.1:
        return None
    return tape, truth.step, investigate(tape, agent).step


def ask(model, tape):
    brief = tape.open().brief()
    steps = "\n".join(f"Step {t + 1}: {json.dumps(s['action'])}\n  Result: {s['seen']}" for t, s in enumerate(tape.steps))
    try:
        return int(json.loads(model.ask([{"role": "user", "content": ASK.format(steps=steps, **brief)}], 0))["step"]) - 1
    except (ValueError, KeyError, TypeError):
        return None


def main():
    wanted, model, rows = int(sys.argv[1]), Model(heat=0), []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for day in DAYS:
            found = [f for f in pool.map(failure, [(i, day) for i in range(wanted * 8)], chunksize=2) if f][:wanted]
            mine = [(ask(model, tape) == truth, ours == truth) for tape, truth, ours in found]
            rows += mine
            print(f"{day}: {len(mine)} failures. AI judge {share(j for j, _ in mine)}. Rewind {share(r for _, r in mine)}", flush=True)
    better, worse = sum(r and not j for j, r in rows), sum(j and not r for j, r in rows)
    print(f"All {len(rows)}: AI judge {share(j for j, _ in rows)}. Rewind {share(r for _, r in rows)}. Only Rewind right {better} times, only the judge {worse}, by luck {by_luck(better, worse):.2g}")


if __name__ == "__main__":
    main()
