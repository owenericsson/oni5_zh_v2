import unittest
from scripts.shadow import capacity


class ShadowCapacity(unittest.TestCase):
    def test_guard_and_dual_ceiling(self):
        costs=[900,2200,2300]+[0]*53
        self.assertEqual(capacity(2504,costs,1024,456),1)
        self.assertEqual(capacity(2756,costs,1024,456),2)
        self.assertEqual(capacity(3528,costs,1024,456),3)
        self.assertEqual(capacity(3528,costs,1024,900),2)

    def test_missing_and_reordered(self):
        for bad in ([1],[0,3]+[0]*54,[2,1]+[0]*54,[2,2]+[0]*54):
            with self.assertRaises(ValueError):capacity(100,bad,10,5)

    def test_short_gap(self):
        self.assertEqual(capacity(400,[0]*56,1024,456),0)
