import copy
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rewind.blame import decisive, drops  # noqa: E402
from rewind.clerk import Clerk  # noqa: E402
from rewind.desk import Desk  # noqa: E402
from rewind.noise import Noise  # noqa: E402
from rewind.tape import Tape, branch, certify, record  # noqa: E402

A = Clerk()


class Recording(unittest.TestCase):
    def test_every_run_replays_exactly(self):
        for i in range(200):
            t = record(A, Noise(i))
            self.assertTrue(certify(t, A)["exact"], i)

    def test_a_tape_survives_saving(self):
        t = record(A, Noise("x"))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.jsonl")
            t.save(p)
            self.assertEqual(Tape.load(p), t)

    def test_any_tampering_is_noticed(self):
        t = record(A, Noise(3))
        for key, value in (("seen", "x"), ("mark", "x"), ("action", {"tool": "finish", "args": {}})):
            bad = copy.deepcopy(t)
            bad.steps[2][key] = value
            c = certify(bad, A)
            self.assertFalse(c["exact"])
            self.assertEqual(c["first_difference"], 2)

    def test_forgetting_part_of_the_world_is_noticed(self):
        t = next(t for t in (record(A, Noise(i)) for i in range(99)) if any(s["action"]["tool"] == "email" for s in t.steps))
        i = next(i for i, s in enumerate(t.steps) if s["action"]["tool"] == "email")
        t.steps[i]["world"]["refunds"] = []
        self.assertFalse(certify(t, A)["exact"])


class Branching(unittest.TestCase):
    def test_unchanged_luck_gives_the_same_ending_from_every_step(self):
        for i in range(60):
            n = Noise(i)
            t = record(A, n)
            for s in range(len(t.steps)):
                self.assertEqual(branch(t, A, s, n), t.right)

    def test_forking_and_starting_over_agree_but_forking_does_less(self):
        t = record(A, Noise(5))
        a, b = [0], [0]
        self.assertEqual(drops(t, A, 8, fork=True, count=a), drops(t, A, 8, fork=False, count=b))
        self.assertLess(a[0], b[0])

    def test_a_branch_never_changes_the_tape(self):
        t = record(A, Noise(5))
        before = copy.deepcopy(t)
        drops(t, A, 5)
        self.assertEqual(t, before)

    def test_luck_is_shared_only_from_the_switch(self):
        a, b = Noise(1), Noise(1).then(4, "z")
        self.assertEqual([a.draw(i, "q") for i in range(4)], [b.draw(i, "q") for i in range(4)])
        self.assertEqual(b.draw(5, "q"), Noise(2).then(3, "z").draw(5, "q"))
        self.assertNotEqual(a.draw(5, "q"), b.draw(5, "q"))


class Blame(unittest.TestCase):
    def test_a_single_planted_mistake_is_found(self):
        # Only one thing can go wrong, so there is only one right answer
        for slip, tool in (({"person": 0.4, "notice": 0, "policy": 0, "sum": 0}, "list_orders"), ({"person": 0, "policy": 0, "sum": 0.4}, "refund")):
            agent, found = Clerk({**slip, "retry": 1}), 0
            for i in range(400):
                t = record(agent, Noise(i))
                if not t.right:
                    found += 1
                    self.assertEqual(t.steps[decisive(drops(t, agent, 40))]["action"]["tool"], tool)
                if found == 15:
                    break
            self.assertEqual(found, 15)

    def test_drops_add_up_to_what_was_lost(self):
        t = next(t for t in (record(A, Noise(i)) for i in range(99)) if not t.right)
        d = drops(t, A, 50)
        start = sum(branch(t, A, 0, Noise(*t.noise).then(0, f"{t.noise[0]}/blame/{j}")) for j in range(50)) / 50
        self.assertAlmostEqual(sum(d), start)


    def test_different_tapes_get_different_futures(self):
        n = Noise("a").then(2, "a/blame/0"), Noise("b").then(2, "b/blame/0")
        self.assertNotEqual(n[0].draw(5, "q"), n[1].draw(5, "q"))


class World(unittest.TestCase):
    def test_the_checker(self):
        d, n = Desk(), Noise("calm")
        quiet = type("Q", (), {"draw": lambda *a: 0.99})()
        d.run({"tool": "refund", "args": {"order": "o11", "amount": 1440.0}}, 0, quiet)
        d.run({"tool": "email", "args": {"customer": "c1", "amount": 1440.0}}, 1, quiet)
        self.assertFalse(d.right())
        d.run({"tool": "finish"}, 2, quiet)
        self.assertTrue(d.right())
        d.run({"tool": "refund", "args": {"order": "o11", "amount": 1440.0}}, 3, quiet)
        self.assertFalse(d.right())


if __name__ == "__main__":
    unittest.main()
