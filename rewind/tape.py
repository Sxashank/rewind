"""Recording a run, proving it replays exactly, and branching from any step."""
import json
from dataclasses import dataclass, field

from .desk import Desk
from .noise import Noise

LIMIT = 24


@dataclass
class Tape:
    job: dict
    noise: list
    steps: list = field(default_factory=list)  # {action, seen, world (before the step), mark (after the step)}
    right: bool = False

    def past(self, step):
        return [(s["action"], s["seen"]) for s in self.steps[:step]]

    def save(self, path):
        with open(path, "w", encoding="utf8") as f:
            f.write(json.dumps({"job": self.job, "noise": self.noise, "right": self.right}) + "\n")
            f.writelines(json.dumps(s) + "\n" for s in self.steps)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf8") as f:
            head, *steps = [json.loads(line) for line in f]
        return cls(head["job"], head["noise"], steps, head["right"])


def play(agent, desk, noise, past=(), step=0, tape=None, count=None):
    """Runs the agent from a given step to the end. `count` adds up the steps actually executed."""
    past = list(past)
    while step < LIMIT and not desk.state["closed"]:
        before = desk.save() if tape else None
        action = agent.act(desk.state["job"], past, step, noise)
        seen = desk.run(action, step, noise)
        past.append((action, seen))
        if tape:
            tape.steps.append({"action": action, "seen": seen, "world": before, "mark": desk.mark()})
        if count is not None:
            count[0] += 1
        step += 1
    return desk.right()


def record(agent, noise, person="Asha Rao", item="kettle"):
    desk = Desk(person, item)
    tape = Tape(dict(desk.state["job"]), noise.save())
    tape.right = play(agent, desk, noise, tape=tape)
    return tape


def certify(tape, agent):
    """Replays the tape two ways and compares every step with what was recorded.

    `rebuilt` runs everything again from the start. `restored` starts each step from its own saved state,
    which is what a branch does. Both are compared with the live run, not with each other: copies can
    agree with one another and still all be wrong (Pakhomov and Nijkamp, 2026).
    """
    noise, desk, past = Noise(*tape.noise), Desk(**tape.job), []
    rebuilt = restored = 0
    first = None

    def same(world, before, i, s):
        try:
            action = agent.act(tape.job, before, i, noise)
        except (ValueError, KeyError, StopIteration):  # a damaged past can make the agent fail outright
            return False
        return action == s["action"] and world.run(action, i, noise) == s["seen"] and world.mark() == s["mark"]

    for i, s in enumerate(tape.steps):
        ok, ok2 = same(desk, past, i, s), same(Desk.load(s["world"]), tape.past(i), i, s)
        rebuilt, restored = rebuilt + ok, restored + ok2
        past.append((s["action"], s["seen"]))
        if first is None and not (ok and ok2):
            first = i
        if not ok:  # carry on from the recorded world, so one difference isn't counted again at every later step
            desk = Desk.load(tape.steps[i + 1]["world"]) if i + 1 < len(tape.steps) else desk
    n = len(tape.steps)
    return {"steps": n, "rebuilt": rebuilt, "restored": restored, "first_difference": first, "exact": rebuilt == restored == n}


def branch(tape, agent, step, noise, count=None, fork=True):
    """Lets the agent decide again from `step`. Without `fork`, the earlier steps are executed again first."""
    if fork:
        desk = Desk.load(tape.steps[step]["world"]) if step < len(tape.steps) else None
    else:
        desk, old = Desk(**tape.job), Noise(*tape.noise)
        for i, s in enumerate(tape.steps[:step]):
            desk.run(s["action"], i, old)
        if count is not None:
            count[0] += step
    if desk is None:
        return tape.right
    return play(agent, desk, noise, tape.past(step), step, count=count)
