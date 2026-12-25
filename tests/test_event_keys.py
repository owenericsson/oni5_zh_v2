import struct
import unittest

from scripts.event_keys import compare


class EventKeys(unittest.TestCase):
    def test_real_cursor_required(self):
        trace = struct.pack('<9H',10,4,0x2030,0,0,0,0,0x7334,0)
        trace += struct.pack('<9H',10,0x21,0x6e88,0,0,0,0,0,0xdfff)
        row = [10,0x21,0x6e88,0,0,0,0,0xdfff,0,0,4,0x3335]
        keys = {0x13334:b'\x0453'}
        self.assertEqual(compare(trace,[row],keys),([keys[0x13334]],0))
        for i in (0,1,7,10,11):
            changed = row.copy()
            changed[i] -= 1
            with self.assertRaises(ValueError):
                compare(trace,[changed],keys)
        with self.assertRaises(ValueError):
            compare(trace,[row],{0x13335:keys[0x13334]})
        with self.assertRaises(ValueError):
            compare(trace,[],keys)
