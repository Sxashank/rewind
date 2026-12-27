import unittest

from rewind.agents.model import read
from rewind.worlds import WORLDS, Desk, Diary


class Calm:
    def draw(self, question=""):
        return 0.99


def do(world, *calls):
    for tool, args in calls:
        world.run({"tool": tool, "args": args}, Calm())
    return world.right()


class Worlds(unittest.TestCase):
    def test_the_desk_checks_amount_person_and_order(self):
        good = [("refund", {"order": "o11", "amount": 1440}), ("email", {"customer": "c1", "amount": 1440}), ("finish", {})]
        job = {"person": "Asha Rao", "item": "kettle"}
        self.assertTrue(do(Desk(job), *good))
        self.assertFalse(do(Desk(job), *good[:2]))
        self.assertFalse(do(Desk(job), good[0], *good))
        self.assertFalse(do(Desk(job), ("refund", {"order": "o11", "amount": 1800}), *good[1:]))
        self.assertFalse(do(Desk(job), good[0], ("email", {"customer": "c2", "amount": 1440}), good[2]))

    def test_a_late_order_gets_nothing(self):
        job = {"person": "Asha Roy", "item": "fan"}
        self.assertTrue(do(Desk(job), ("email", {"customer": "c2", "amount": 0}), ("finish", {})))
        self.assertFalse(do(Desk(job), ("refund", {"order": "o22", "amount": 2080}), ("email", {"customer": "c2", "amount": 2080}), ("finish", {})))

    def test_the_diary_wants_the_first_free_hour(self):
        tell = lambda h: [("tell", {"person": p, "hour": h}) for p in ("Asha", "Dev", "Meera")]  # noqa: E731
        self.assertTrue(do(Diary({"day": 0}), ("book", {"hour": 15}), *tell(15), ("finish", {})))
        self.assertFalse(do(Diary({"day": 0}), ("book", {"hour": 16}), *tell(16), ("finish", {})))

    def test_strange_calls_never_crash_a_world(self):
        for world in WORLDS.values():
            for tool in ("nonsense", "find_customer", "list_orders", "open_order", "refund", "email", "read_diary", "book", "tell"):
                for args in ({}, {"name": None}, {"customer": 5, "order": "x", "amount": "lots"}, {"person": 3, "hour": "9"}, {"order": ["o11"], "customer": {"a": 1}, "person": []}):
                    self.assertIsInstance(world(world.JOBS[0]).run({"tool": tool, "args": args}, Calm()), str)

    def test_a_reply_that_is_not_a_tool_call_becomes_a_visible_step(self):
        self.assertEqual(read("hello")["tool"], "nonsense")
        self.assertEqual(read("[]")["tool"], "nonsense")
        self.assertEqual(read('{"tool":"finish","args":null}'), {"tool": "finish", "args": {}})


if __name__ == "__main__":
    unittest.main()
