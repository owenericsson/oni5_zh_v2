import unittest
from types import SimpleNamespace

from scripts.draw_cost import column, loads


class DrawCost(unittest.TestCase):
    def test_wrap_poll_and_stack(self):
        pcs = [0x176e,0x1803,0x19e5,0x19f7,0x19f7,0x19fe,0x19e5,0x19f7,0x19fe,0x1774]
        rows = [(1,pc,70000,0xdff1) for pc in pcs]
        rows[-1] = (2,0x1774,876,0xdff1)
        self.assertEqual(column(rows),(275,1,False))
        with self.assertRaises(ValueError):
            column(rows[:7]+rows[8:])
        rows[-1] = (2,0x1774,876,0xdff3)
        with self.assertRaises(ValueError):
            column(rows)

    def test_lifetime_not_line(self):
        a,b = [SimpleNamespace(key=i) for i in range(2)]
        lines = [(a,1,[b'\0\0',b'']),(a,3,[b'\0\1']),(b,5,[b'\0\1'])]
        self.assertEqual(list(loads(lines)),[1,0,1,2])
