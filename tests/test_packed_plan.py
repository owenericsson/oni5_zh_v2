import unittest
from scripts.packed_plan import pack,unpack,merge,split


class PackedPlan(unittest.TestCase):
    def test_repeat_and_long_skip(self):
        ticks=[(True,[3,1,3,1])]+[(False,[])]*70+[(False,[1,3,1,3])]
        raw=pack([183,128],ticks,[807,0])
        decoded=split(merge(raw))
        self.assertEqual(decoded,unpack(raw))
        self.assertEqual(list(decoded[0]),[183,128])
        self.assertEqual(len(decoded[1]),72)

    def test_colliding_destinations(self):
        with self.assertRaises(ValueError):pack([128,128],[(True,[1,2,1,2])],[1,2])
