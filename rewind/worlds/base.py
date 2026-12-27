"""What a world must offer so that Rewind can go back in it.

Everything that can change lives in `state`, as plain JSON. That is what makes a step possible to save,
restore and compare. To bring your own world, subclass this and fill in `rules`, `JOBS`, `start`, `task`,
`use` and `right`. `use` must check its inputs before it changes anything.
"""
import copy
import hashlib
import json


class World:
    name = ""
    rules = ""   # what the agent is told about its tools
    JOBS = []

    def __init__(self, job, state=None):
        self.job = job
        self.state = copy.deepcopy(state) if state is not None else {"closed": False, **self.start()}

    def start(self):
        return {}

    def task(self):
        raise NotImplementedError

    def use(self, tool, args, luck):
        """Runs one tool and returns the text the agent sees."""
        raise NotImplementedError

    def right(self):
        raise NotImplementedError

    def brief(self):
        return {"rules": self.rules, "task": self.task(), "job": self.job}

    def run(self, action, luck):
        if action["tool"] == "finish":
            self.state["closed"] = True
            return "Closed."
        try:
            return self.use(action["tool"], action["args"], luck)
        except (TypeError, ValueError, AttributeError):  # models sometimes send a list where a name belongs
            return "Those inputs don't fit this tool."

    @property
    def closed(self):
        return self.state["closed"]

    def save(self):
        return copy.deepcopy(self.state)

    def mark(self):
        """A fingerprint of everything the world remembers."""
        return hashlib.sha256(json.dumps(self.state, sort_keys=True).encode()).hexdigest()[:16]
