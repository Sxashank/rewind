"""Does the tape really replay? Blame means nothing if going back doesn't bring back the same moment.

Every step is asked again twice: once in a world rebuilt from the start, once in a world restored from the
tape, which is what a branch uses. Both are compared with the live run and not with each other, because
copies can agree with one another and all be wrong (Pakhomov and Nijkamp, 2026).
"""
from .luck import Luck, answers, decides


def certify(tape, agent):
    luck, n = Luck(*tape.luck), len(tape.steps)
    brief, rebuilt_world = tape.open().brief(), tape.open()
    rebuilt = restored = 0
    first = None
    for t, step in enumerate(tape.steps):
        def same(world):
            try:
                action = agent.act(brief, tape.past(t), luck.at(decides(t)))  # noqa: B023
            except (ValueError, KeyError, StopIteration):  # a damaged past can make the agent fail outright
                return False
            seen = world.run(action, luck.at(answers(t)))  # noqa: B023
            return (action, seen, world.mark()) == (step["action"], step["seen"], step["mark"])  # noqa: B023

        a, b = same(rebuilt_world), same(tape.open(t))
        rebuilt, restored = rebuilt + a, restored + b
        if first is None and not (a and b):
            first = t
        if not a and t + 1 < n:  # carry on from the recorded world, so one difference isn't counted at every later step
            rebuilt_world = tape.open(t + 1)
    return {"steps": n, "rebuilt": rebuilt, "restored": restored, "first_difference": first, "exact": rebuilt == restored == n}
