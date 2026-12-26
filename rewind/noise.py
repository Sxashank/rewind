"""Randomness that can be replayed, forked and shared.

Every random choice is a pure function of (run, step, who is asking). Nothing depends on how many
numbers were drawn before, so a run can restart at any step and see exactly the same luck, and two
different futures can be given the same luck from a chosen step onwards.
"""
import hashlib
import struct


class Noise:
    def __init__(self, run, switch=0, after=None):
        self.run, self.switch, self.after = str(run), switch, after

    def then(self, step, run):
        """The same luck before `step`, and the luck of another run from `step` on."""
        return Noise(self.run, step, str(run))

    def draw(self, step, who):
        """A number in [0, 1) for one question asked at one step."""
        run = self.after if self.after is not None and step >= self.switch else self.run
        h = hashlib.blake2b(f"{run}|{step}|{who}".encode(), digest_size=8).digest()
        return struct.unpack("<Q", h)[0] / 2**64

    def save(self):
        return [self.run, self.switch, self.after]
