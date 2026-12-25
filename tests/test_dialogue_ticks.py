import struct
import unittest

from scripts.dialogue_lines import Dialogue, Clause
from scripts.dialogue_ticks import paired, ticks


class TickTests(unittest.TestCase):
    def test_pairs(self):
        for n in range(1,19):
            row = bytes(range(n)), bytes(range(n, 2*n))
            parts = paired(row,18)
            self.assertEqual(len(parts),18)
            self.assertTrue(parts[0])
            self.assertEqual(b''.join(parts)[::2],row[0])
            self.assertEqual(b''.join(parts)[1::2],row[1])
            self.assertLessEqual(max(map(len,parts)),6)
        with self.assertRaises(ValueError):
            paired((bytes(4),bytes(4)),1)

    def test_trace(self):
        def event(pc, addr=0, value=0, de=0, sp=0xdffb):
            return struct.pack('<9H',8,36 if pc==0x2030 else 33,pc,0,value<<8,0,de,addr,sp)
        record = Dialogue('example',0x10000,0x10003,(Clause('字','end',0x10002,()),))
        entry = event(0x2030,0x4000)+event(0x6e88,sp=0xdfff)
        end = event(0x2030,0x4002)+event(0x1751,value=127)
        trace = entry+event(0x1751,value=130)+event(0x1751,de=256,sp=0xdff3)
        self.assertEqual(list(ticks(trace+end,[record])),[(record,8,((1,1),))])
        for invalid in (trace,entry+end,entry+event(0x1751,de=257)+end,trace+entry):
            with self.assertRaisesRegex(ValueError,'example'):
                list(ticks(invalid,[record]))
