"""Does a fix really work?

A rule is tried next to two rivals: no rule at all, and a placebo of about the same length that says nothing
useful. All three get the same luck. A rule that can't beat the placebo hasn't fixed anything (Canale and
Soulis, 2026).
"""
from math import comb

from .futures import Futures
from .luck import Luck
from .tape import record

PLACEBO = "Take care with the wording of every reply, keep a calm and friendly tone, and work through the request in an orderly way from beginning to end."


def rivals(agent, rule):
    return {"none": agent, "placebo": agent.with_rule(PLACEBO), "rule": agent.with_rule(rule)}


def here(tape, agents, step, futures=12, watch=None):
    """Goes back to one step of a failed run and lets each rival carry on from there."""
    play = {name: Futures(tape, a, "fix") for name, a in agents.items()}
    return race({name: lambda j, p=p: p.ending(2 * step, j).right for name, p in play.items()}, range(futures), watch)


def everywhere(world, agents, jobs, salt="fix", watch=None):
    """Runs whole jobs from the start, to see whether the rule helps in general or breaks something else."""
    cases = [(i, job) for i, job in enumerate(jobs)]
    return race({name: lambda c, a=a: record(a, world(c[1]), Luck(f"{salt}/{c[0]}")).right for name, a in agents.items()}, cases, watch)


def race(rivals, cases, watch=None):
    won = {name: [] for name in rivals}
    for case in cases:
        for name, run in rivals.items():
            won[name].append(bool(run(case)))
        if watch:
            watch(won)
    return verdict(won)


def verdict(won):
    out = {"runs": len(won["rule"]), "right": {name: sum(w) for name, w in won.items()}}
    for rival in ("none", "placebo"):
        fixed = sum(r and not o for r, o in zip(won["rule"], won[rival]))
        broke = sum(o and not r for r, o in zip(won["rule"], won[rival]))
        out[rival] = {"fixed": fixed, "broke": broke, "luck": by_luck(fixed, broke)}
    out["works"] = all(out[r]["fixed"] > out[r]["broke"] and out[r]["luck"] < 0.05 for r in ("none", "placebo"))
    return out


def by_luck(fixed, broke):
    """The chance of a split at least this uneven, either way, if the two were really the same (sign test)."""
    n, k = fixed + broke, max(fixed, broke)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2**n) if n else 1.0
