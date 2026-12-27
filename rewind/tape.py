"""The recording of one run: every decision, every answer, and the world before each step."""
import json
from dataclasses import dataclass, field

from .luck import Luck, answers, decides
from .worlds import WORLDS

LIMIT = 24


@dataclass
class Tape:
    world: str
    job: dict
    luck: list
    steps: list = field(default_factory=list)  # {action, seen, before: the state, mark: fingerprint after}
    right: bool = False
    agent: str = ""

    def past(self, step):
        return [(s["action"], s["seen"]) for s in self.steps[:step]]

    def open(self, step=0):
        """The world exactly as it was before `step`."""
        return WORLDS[self.world](self.job, self.steps[step]["before"] if step else None)

    def save(self, path):
        head = {"world": self.world, "job": self.job, "luck": self.luck, "right": self.right, "agent": self.agent}
        with open(path, "w", encoding="utf8") as f:
            f.writelines(json.dumps(row) + "\n" for row in (head, *self.steps))

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf8") as f:
            head, *steps = map(json.loads, f)
        return cls(head["world"], head["job"], head["luck"], steps, head["right"], head.get("agent", ""))


def record(agent, world, luck, watch=None):
    """Runs the agent until it finishes or runs out of steps, writing everything down."""
    luck = luck if isinstance(luck, Luck) else Luck(luck)
    tape, brief = Tape(world.name, world.job, luck.save(), agent=agent.name), world.brief()
    while not world.closed and len(tape.steps) < LIMIT:
        t, before = len(tape.steps), world.save()
        action = agent.act(brief, tape.past(t), luck.at(decides(t)))
        seen = world.run(action, luck.at(answers(t)))
        tape.steps.append({"action": action, "seen": seen, "before": before, "mark": world.mark()})
        if watch:
            watch(tape)
    tape.right = world.right()
    return tape
