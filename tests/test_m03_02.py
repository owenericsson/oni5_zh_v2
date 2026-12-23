import json
import unittest

from scripts.events import ROOT, reads, verify_trace


class VillageTrace(unittest.TestCase):
    def setUp(self):
        self.rom = bytearray(0x40000)
        self.rom[0x30ee5] = 0x61
        self.before = (1, 0x2c, 0x2030, 0x46, 0, 0, 0, 0x4ee5, 0)
        self.after = (1, 0x2c, 0x2031, 0xf1, 0, 0x6100, 0, 0x4ee5, 0)

    def test_controller_bits(self):
        self.assertEqual(reads([self.before, self.after], self.rom), [(12, 0x4ee5, 0x61)])

    def test_missing_after(self):
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            reads([self.before], self.rom)

    def test_wrong_value(self):
        self.rom[0x30ee5] ^= 1
        with self.assertRaisesRegex(ValueError, 'wrong byte'):
            reads([self.before, self.after], self.rom)

    def test_no_reusing_first_window(self):
        graph = json.loads((ROOT/'data/village-entry.json').read_text())
        graph['paths']['again'] = graph['paths']['talk']
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            verify_trace(b'', self.rom, graph)
