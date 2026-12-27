import tempfile
import unittest
from unittest import mock

from rewind import case, lab
from rewind.agents import Clerk
from rewind.fix import by_luck, everywhere, here
from rewind.tape import record
from rewind.worlds import Desk

SLOPPY, CAREFUL = Clerk(person=0.5, notice=0), Clerk(person=0)


class Fixes(unittest.TestCase):
    def test_a_real_fix_works(self):
        out = everywhere(Desk, {"none": SLOPPY, "placebo": SLOPPY, "rule": CAREFUL}, Desk.JOBS * 5)
        self.assertTrue(out["works"])
        self.assertGreater(out["right"]["rule"], out["right"]["none"])

    def test_a_useless_fix_does_not(self):
        out = everywhere(Desk, {"none": SLOPPY, "placebo": SLOPPY, "rule": SLOPPY}, Desk.JOBS * 5)
        self.assertFalse(out["works"])
        self.assertEqual(out["none"], {"fixed": 0, "broke": 0, "luck": 1.0})

    def test_a_fix_no_better_than_the_placebo_does_not_count(self):
        self.assertFalse(everywhere(Desk, {"none": SLOPPY, "placebo": CAREFUL, "rule": CAREFUL}, Desk.JOBS * 5)["works"])

    def test_a_fix_can_be_tried_from_the_step_that_failed(self):
        tape = next(t for t in (record(SLOPPY, Desk(Desk.JOBS[0]), i) for i in range(50)) if not t.right)
        step = next(i for i, s in enumerate(tape.steps) if s["action"]["tool"] == "list_orders")
        out = here(tape, {"none": SLOPPY, "placebo": SLOPPY, "rule": CAREFUL}, step, 30)
        self.assertGreater(out["right"]["rule"], out["right"]["none"])

    def test_a_rule_is_saved_with_both_of_its_results(self):
        class Teachable(Clerk):
            def with_rule(self, rule):
                return Teachable(person=0) if rule == "Check the name." else self

        agent = Teachable(person=0.6, notice=0)
        with tempfile.TemporaryDirectory() as shelf, mock.patch.object(case, "SHELF", shelf), mock.patch.object(lab, "by_name", lambda name: agent):
            done = next(d for d in (lab.new_run("desk", 0, "x", luck=f"0000000{i}") for i in range(9)) if d["finding"]["verdict"] == "found")
            lab.try_fix(done["id"], "Check the name.", 12, 24)
            again = lab.try_fix(done["id"], "Check the name.", 12, 24)
            self.assertEqual(len(again["fixes"]), 1)
            self.assertEqual((again["fixes"][0]["here"]["runs"], [e["runs"] for e in again["fixes"][0]["everywhere"]]), (12, [24, 24]))
            first, second = again["fixes"][0]["everywhere"]
            self.assertTrue(second["works"])
            self.assertNotEqual(first, second)  # new luck, so new evidence
            self.assertTrue(case.index()[0]["fixed"])

    def test_an_agent_that_cannot_read_rules_says_so(self):
        with tempfile.TemporaryDirectory() as shelf, mock.patch.object(case, "SHELF", shelf):
            done = lab.new_run("desk", 0, "stand-in")
            with self.assertRaisesRegex(ValueError, "can't read rules"):
                lab.try_fix(done["id"], "Be careful.")

    def test_the_sign_test(self):
        self.assertEqual(by_luck(0, 0), 1)
        self.assertEqual(by_luck(5, 5), 1)
        self.assertAlmostEqual(by_luck(6, 0), 2 / 64)


if __name__ == "__main__":
    unittest.main()
