import copy
import unittest

from rewind.agents import Clerk
from rewind.blame import biggest_drop, choices, investigate
from rewind.futures import Futures
from rewind.tape import record
from rewind.worlds import Desk

A = Clerk()


def failures(agent, count, jobs=Desk.JOBS):
    found, i = [], 0
    while len(found) < count:
        tape = record(agent, Desk(jobs[i % len(jobs)]), f"t{i}")
        i += 1
        if not tape.right:
            found.append(tape)
    return found


class Engine(unittest.TestCase):
    def test_merging_changes_the_work_and_never_the_answer(self):
        for tape in failures(A, 12):
            a, b = Futures(tape, A), Futures(tape, A, merge=False)
            for j in range(6):
                self.assertEqual(a.column(j), b.column(j))
            self.assertLess(a.made, b.made)
            self.assertEqual(a.unshared, b.made)
            self.assertEqual(b.unshared, b.made)

    def test_going_back_with_the_same_luck_changes_nothing(self):
        for tape in failures(A, 8):
            futures = Futures(tape, A)
            futures.luck.then = lambda moment, run, luck=futures.luck: luck
            self.assertEqual({e.right for e in futures.column(0)}, {False})

    def test_going_back_never_changes_the_tape(self):
        tape = failures(A, 1)[0]
        before = copy.deepcopy(tape)
        investigate(tape, A)
        self.assertEqual(tape, before)

    def test_two_tapes_get_different_futures(self):
        a, b = failures(A, 2)
        self.assertNotEqual(Futures(a, A).name, Futures(b, A).name)


class Blame(unittest.TestCase):
    calm = {"person": 0, "notice": 0, "policy": 0, "sum": 0, "retry": 1}

    def blamed(self, jobs=Desk.JOBS, **slips):
        agent = Clerk(**{**self.calm, **slips})
        for tape in failures(agent, 10, jobs):
            f = investigate(tape, agent)
            self.assertEqual(f.verdict, "found")
            yield f.who, tape.steps[f.step]["action"]["tool"]

    def test_the_only_possible_mistake_is_found(self):
        self.assertEqual(set(self.blamed(person=0.4)), {("agent", "list_orders")})
        self.assertEqual(set(self.blamed(sum=0.4)), {("agent", "refund")})

    def test_a_tool_is_blamed_when_the_agent_did_nothing_new(self):
        # An agent that never retries always carries on after a timeout, so only the timeout can lose the task
        self.assertEqual({who for who, _ in self.blamed(retry=0)}, {"tool"})

    def test_a_task_the_agent_can_never_do_blames_no_step(self):
        agent = Clerk(**{**self.calm, "person": 1})
        for tape in failures(agent, 5):
            self.assertEqual(investigate(tape, agent).verdict, "unlikely")

    def test_a_run_that_worked_has_no_culprit(self):
        tape = next(t for t in (record(A, Desk(Desk.JOBS[0]), i) for i in range(20)) if t.right)
        self.assertEqual(investigate(tape, A).verdict, "worked")

    def test_drops_add_up_to_everything_that_was_lost(self):
        f = investigate(failures(A, 1)[0], A)
        self.assertAlmostEqual(sum(a - b for a, b in zip(f.chances, f.chances[1:])), f.chances[0])

    def test_a_coin_flip_is_not_called_certain(self):
        self.assertLess(max(biggest_drop([[1, 0, 0, 0], [0, 1, 0, 0]] * 4)), 0.7)
        self.assertLess(max(biggest_drop([[1, 0, 0, 0]])), 0.8)
        self.assertGreater(biggest_drop([[1, 0, 0, 0]] * 8)[0], 0.95)

    def test_choices_cover_every_future(self):
        tape = failures(A, 1)[0]
        f = investigate(tape, A)
        for step in range(len(tape.steps)):
            rows = choices(f, step)
            self.assertEqual(sum(r["times"] for r in rows), len(f.futures))
            self.assertEqual(sum(r["right"] for r in rows), round(f.chances[2 * step] * len(f.futures)))


if __name__ == "__main__":
    unittest.main()
