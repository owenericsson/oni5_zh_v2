import unittest
from scripts.bridge_check import bridges


class BridgeTest(unittest.TestCase):
    def rows(self,caller=0x17fe):
        rows=[[0]*15 for _ in range(4)]
        for row,pc in zip(rows,(0x1bae,0x7000,0x1bb1,0x1bbc)):
            row[2]=pc;row[7]=0xdff1
        rows[1][1]=48;rows[1][7]-=14
        rows[2][6]=6;rows[3][8]=caller
        return rows

    def test_reject_early_frame(self):
        self.assertEqual(bridges(self.rows(),0x7000)['0x17fe'],1)
        with self.assertRaisesRegex(ValueError,'frame caller'):
            bridges(self.rows(0x7873),0x7000)

    def test_reject_changed_flags_or_stack(self):
        for index in (3,7):
            rows=self.rows();rows[2][index]^=1
            with self.assertRaisesRegex(ValueError,'register'):
                bridges(rows,0x7000)
