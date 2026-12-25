import unittest
from scripts.handoff import schedule


class Handoff(unittest.TestCase):
    def test_last_slot_late(self):
        self.assertEqual(schedule({128:0,129:1500},2000,2),-268)

    def test_earliest_fit(self):
        self.assertEqual(schedule({128:8000,129:0,130:768},1536,2),0)

    def test_short(self):
        self.assertIsNone(schedule({128:0},10000,2))
