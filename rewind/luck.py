"""Randomness that can be replayed, forked and shared.

A run is a row of moments. Step t has two: 2t, where the agent decides, and 2t + 1, where the tool answers.
Every random number depends only on (run, moment, question), never on how many were drawn before. So a run
can restart at any moment with the same luck, and two futures can share their luck from there on.
"""
import hashlib


def decides(step):
    return 2 * step


def answers(step):
    return 2 * step + 1


class Luck:
    def __init__(self, run, switch=None, after=None):
        self.run, self.switch, self.after = str(run), switch, after

    def then(self, moment, run):
        """The same luck before `moment`, and another run's luck from there on."""
        return Luck(self.run, moment, str(run))

    def at(self, moment):
        run = self.run if self.switch is None or moment < self.switch else self.after
        return Draw(f"{run}|{moment}")

    def save(self):
        return [self.run, self.switch, self.after]


class Draw:
    """The luck of one moment. All that an agent or a tool ever sees of it."""

    def __init__(self, key):
        self.key = key

    def draw(self, question=""):
        """A number from 0 up to, but not including, 1."""
        h = hashlib.blake2b(f"{self.key}|{question}".encode(), digest_size=8).digest()
        return (int.from_bytes(h, "little") >> 11) / 2**53
