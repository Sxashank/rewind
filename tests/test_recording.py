import copy
import os
import tempfile
import unittest

from rewind.agents import Clerk
from rewind.luck import Luck
from rewind.proof import certify
from rewind.tape import Tape, record
from rewind.worlds import Desk

A = Clerk()


def run(i, agent=A):
    return record(agent, Desk(Desk.JOBS[i % len(Desk.JOBS)]), i)


class Recording(unittest.TestCase):
    def test_every_run_replays_exactly(self):
        for i in range(120):
            self.assertTrue(certify(run(i), A)["exact"], i)

    def test_a_tape_survives_saving(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.jsonl")
            run(3).save(path)
            self.assertEqual(Tape.load(path), run(3))

    def test_any_tampering_is_noticed_at_the_right_step(self):
        for key, value in (("seen", "x"), ("mark", "x"), ("action", {"tool": "finish", "args": {}})):
            tape = copy.deepcopy(run(3))
            tape.steps[2][key] = value
            proof = certify(tape, A)
            self.assertFalse(proof["exact"])
            self.assertEqual(proof["first_difference"], 2)

    def test_forgetting_part_of_the_world_is_noticed(self):
        tape = next(t for t in map(run, range(99)) if t.steps[-1]["before"]["emails"])
        tape.steps[-1]["before"]["emails"] = []
        self.assertFalse(certify(tape, A)["exact"])


class SharedLuck(unittest.TestCase):
    def test_luck_changes_only_from_the_switch(self):
        a, b = Luck(1), Luck(1).then(4, "z")
        for moment in range(8):
            same = a.at(moment).draw("q") == b.at(moment).draw("q")
            self.assertEqual(same, moment < 4)
        self.assertEqual(b.at(5).draw("q"), Luck(2).then(3, "z").at(5).draw("q"))

    def test_draws_are_spread_evenly(self):
        draws = [Luck(i).at(0).draw() for i in range(4000)]
        self.assertAlmostEqual(sum(draws) / len(draws), 0.5, delta=0.02)
        self.assertTrue(all(0 <= d < 1 for d in draws))


if __name__ == "__main__":
    unittest.main()
