import unittest

from scripts.box_cost import expected, margin


class BoxCost(unittest.TestCase):
    def test_wrap_both_axes(self):
        cells = list(expected(0x9bf7))
        self.assertEqual(len(set(a for a,_ in cells)),160)
        self.assertEqual(cells[9],(0x9be0,0xd4))
        self.assertEqual(cells[20],(0x9817,0xd5))
        self.assertEqual(cells[-1],(0x98ca,0xd3))
        self.assertEqual(sum(v==0xcd for _,v in cells),108)

    def test_retry_limit(self):
        self.assertEqual(margin(9800,753),0)
        self.assertLess(margin(9800,754),0)
