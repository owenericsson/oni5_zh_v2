import unittest

from scripts.event_timing import windows


class Timing(unittest.TestCase):
    def test_fetch_and_borrow(self):
        pcs = [0x695d,0x2030,0x6960,0x6e88,0x16f0,0x1a08,0x16f3,0x1751,0x176e]
        rows = [(5,4 if i==1 else 33,pc,0x5700,0,0,0x7334,0xdfff,0,0,
                 12 if i==8 else 4,0x3334+(i>=2)) for i,pc in enumerate(pcs)]
        self.assertEqual(list(windows(rows,{(4,0x3335)})),[((True,0,0,0),(True,0xdfff))])
        for bad in (rows[1:],rows[:-1],rows[:1]+[rows[0]]+rows[2:],rows[:6]+rows[7:]):
            with self.assertRaises(ValueError):
                list(windows(bad,set()))
