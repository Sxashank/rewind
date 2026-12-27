"""Going back to a moment and letting it play out differently.

One future is one set of luck, tried from every moment of the tape. Because that luck is shared, two runs
that reach the same moment in the same situation must end the same way, so the second is never run. Working
backwards from the end, a moment that repeats what the tape did costs one decision and nothing more.
"""
import hashlib
import json
from dataclasses import dataclass

from .luck import Luck
from .tape import LIMIT


@dataclass(frozen=True)
class Ending:
    right: bool
    decisions: int = 0   # still to be made from here, whether or not they had to be run
    route: tuple = ()    # the actions still to come

    def after_deciding(self):
        return Ending(self.right, self.decisions + 1, self.route)

    def after_doing(self, action):
        return Ending(self.right, self.decisions, (action, *self.route))


class Futures:
    def __init__(self, tape, agent, salt="", share=True, merge=True):
        self.tape, self.agent, self.share, self.merge = tape, agent, share, merge and share
        self.luck, self.brief = Luck(*tape.luck), tape.open().brief()
        self.name = f"{tape.luck}/{salt}"  # each tape gets its own futures, so results on two tapes are independent
        self.made = 0       # decisions the agent really made
        self.unshared = 0   # decisions it would have made if every run went to its end

    def column(self, j):
        """How future j ends from each moment of the tape. The last entry is the tape's own ending."""
        end = 2 * len(self.tape.steps)
        known = self._tape_ending()
        out = [Ending(self.tape.right)]
        for moment in reversed(range(end)):
            out.append(self.ending(moment, j, known if self.merge else {}))
        return out[::-1]

    def ending(self, moment, j, known=None):
        """Goes back to `moment` and plays on to the end, or to a situation whose ending is already known."""
        known = {} if known is None else known
        luck = self.luck.then(moment, f"{self.name}/{j}" + ("" if self.share else f"/{moment}"))
        t = moment // 2
        world, past = self.tape.open(t), self.tape.past(t)
        action = self.tape.steps[t]["action"] if moment % 2 else None
        seen_first = []
        while (here := situation(moment, world, past, action)) not in known:
            if action is None and (world.closed or moment // 2 >= LIMIT):
                known[here] = Ending(world.right())
                break
            seen_first.append((here, action))
            if action is None:
                action = self.agent.act(self.brief, past, luck.at(moment))
                self.made += 1
            else:
                past, action = [*past, (action, world.run(action, luck.at(moment)))], None
            moment += 1
        end = known[here]
        for here, action in reversed(seen_first):
            end = known[here] = end.after_deciding() if action is None else end.after_doing(action)
        self.unshared += end.decisions
        return end

    def _tape_ending(self):
        steps = self.tape.steps
        world = self.tape.open()
        final = situation(2 * len(steps), world, self.tape.past(len(steps)), None, steps[-1]["mark"])
        return {final: Ending(self.tape.right)}


def situation(moment, world, past, action, mark=None):
    """Everything that decides what happens next, apart from the luck."""
    text = json.dumps([moment, mark or world.mark(), past, action], sort_keys=True)
    return hashlib.blake2b(text.encode(), digest_size=12).digest()
