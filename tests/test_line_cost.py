import unittest

from scripts.line_cost import interval, budget


def row(pc,cycles,sp=0xdffb,hl=0,value=0):
    return (1,pc,cycles*4,sp,0,4,7,hl,value<<8)


class LineCost(unittest.TestCase):
    def test_irq_chain_and_nesting(self):
        rows = [row(0x174e,0),row(0x40,20,16),row(0x10000,60,16,0x50),
                row(0x50,60,16),row(0x40,90,6),row(0x10000,130,8),
                row(0x10000,160,18),row(0x1774,200)]
        self.assertEqual(interval(rows),50)
        with self.assertRaises(ValueError):
            interval(rows[:3]+rows[4:])
        with self.assertRaises(ValueError):
            interval([rows[0],row(0xd1a,10),rows[-1]])

    def test_exclude_delays_and_control(self):
        rows = [row(0x6e88,0),row(0x174e,10),row(0x1751,156,value=0x80),
                row(0x1774,510),row(0xd1a,520),row(0x1778,1500),row(0x174e,1550),
                row(0x1751,1696,value=127),row(0x6e8b,1700)]
        self.assertEqual(list(budget(rows,{(4,7):('sample',[[192]])})),[('sample',1,[550],[192])])
