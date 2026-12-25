import unittest
from scripts.reserve_slots import place


class Reserve(unittest.TestCase):
    def test_avoid_except_forced(self):
        self.assertEqual(place([1,2,3,4],3,{3,4},{0:4}),[4,1,2])

    def test_reject_duplicate(self):
        with self.assertRaises(ValueError):place([1,2],2,set(),{0:1,1:1})

    def test_reject_foreign(self):
        with self.assertRaises(ValueError):place([1,2],2,set(),{0:3})
