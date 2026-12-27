"""Which moment lost the task, and how sure are we?

The chance of success is measured from every moment of the tape. A moment is to blame for the drop between
its own chance and the next one: what was lost by the thing that happened there. Each step has two moments,
so a bad decision by the agent and a bad answer from a tool are never mixed up.

Futures are added one at a time until one moment stands out, and the answer may be that none does.
"""
import random
from dataclasses import dataclass, field

from .futures import Futures

SURE = 0.9        # how sure we must be before naming a moment
MATTERS = 0.15    # a smaller drop than this isn't worth anyone's time
FEWEST, MOST = 6, 40


@dataclass
class Finding:
    verdict: str          # worked, found, unsure, unlikely
    moment: int           # the most likely culprit, even when unsure
    sure: float           # the chance that it really is the biggest drop
    chances: list         # success from each moment, ending with what really happened
    suspects: list        # [moment, chance of being the biggest drop], likeliest first
    futures: list = field(repr=False)   # the raw columns, one per future
    made: int = 0
    unshared: int = 0

    @property
    def step(self):
        return self.moment // 2

    @property
    def who(self):
        return "tool" if self.moment % 2 else "agent"

    @property
    def lost(self):
        return self.chances[self.moment] - self.chances[self.moment + 1]


def investigate(tape, agent, most=MOST, sure=SURE, fewest=FEWEST, salt="", watch=None, **kind):
    futures, columns = Futures(tape, agent, salt, **kind), []
    while True:
        columns.append(futures.column(len(columns)))
        finding = judge(tape, columns, sure)
        finding.made, finding.unshared = futures.made, futures.unshared
        if watch:
            watch(finding)
        enough = len(columns) >= fewest and finding.verdict == "found" or len(columns) >= 2 * fewest and not any(finding.chances)
        if enough or len(columns) >= most:
            return finding


def judge(tape, columns, sure=SURE):
    n = len(columns)
    chances = [sum(c[m].right for c in columns) / n for m in range(len(columns[0]))]
    odds = biggest_drop([[a.right - b.right for a, b in zip(c, c[1:])] for c in columns])
    ranked = sorted(range(len(odds)), key=lambda m: (-odds[m], m))
    top = ranked[0]
    if tape.right:
        verdict = "worked"
    elif odds[top] >= sure and chances[top] - chances[top + 1] >= MATTERS:
        verdict = "found"
    elif max(chances) < MATTERS:
        verdict = "unlikely"
    else:
        verdict = "unsure"
    return Finding(verdict, top, odds[top], chances, [[m, odds[m]] for m in ranked if odds[m] >= 0.05], columns)


def biggest_drop(rows, rounds=400):
    """For each moment, the chance that its true drop is the biggest one.

    The futures are reweighted at random many times (a Bayesian bootstrap). One extra imaginary future, spread
    evenly over all moments, keeps a few lucky agreements from looking like certainty.
    """
    n, rng, won = len(rows[0]), random.Random(0), [0] * len(rows[0])
    for _ in range(rounds):
        total = [rng.gammavariate(1 / n, 1) for _ in range(n)]
        for row in rows:
            weight = rng.expovariate(1)
            for m, d in enumerate(row):
                if d:
                    total[m] += weight * d
        won[max(range(n), key=total.__getitem__)] += 1
    return [w / rounds for w in won]


def choices(finding, step):
    """What the agent did at this step in the other futures, and how each choice ended."""
    found = {}
    for column in finding.futures:
        end = column[2 * step]
        action = end.route[0]
        row = found.setdefault(repr(sorted(action["args"].items())) + action["tool"], {"action": action, "times": 0, "right": 0})
        row["times"] += 1
        row["right"] += end.right
    return sorted(found.values(), key=lambda r: (-r["times"], -r["right"]))
