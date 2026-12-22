import json
from pathlib import Path
import subprocess
import sys
import unittest

from scripts.rom_address import ROM_SIZE, address_table, from_offset, selected_bank, to_offset

ROOT = Path(__file__).resolve().parents[1]


class OriginalAddresses(unittest.TestCase):
    def test_profile_and_table(self):
        profile = json.loads((ROOT / 'data/original.json').read_text())
        self.assertEqual((profile['cartridge_type'], profile['rom_bytes'], profile['size_bytes']),
                         (3, ROM_SIZE, 0x40000))
        self.assertEqual((ROOT / 'data/rom-addresses.csv').read_text(), address_table() + '\n')

    def test_every_byte_and_mirror(self):
        for offset in range(0x40000):
            canonical = from_offset(offset)
            mirror = from_offset(offset, mirror=True)
            self.assertEqual(canonical.bank, offset >> 14)
            self.assertEqual(mirror, (canonical.bank + 16, 0x4000 | (offset & 0x3FFF)))
            self.assertEqual(to_offset(*canonical), offset)
            self.assertEqual(to_offset(*mirror), offset)

    def test_bank_crossings(self):
        self.assertEqual(from_offset(0), (0, 0))
        self.assertEqual(from_offset(0x3FFF), (0, 0x3FFF))
        self.assertEqual(from_offset(0x4000), (1, 0x4000))
        for bank in range(2, 16):
            boundary = bank * 0x4000
            self.assertEqual(from_offset(boundary - 1), (bank - 1, 0x7FFF))
            self.assertEqual(from_offset(boundary), (bank, 0x4000))
        self.assertEqual(from_offset(0x3FFFF), (15, 0x7FFF))

    def test_selector_zero_before_capacity_mask(self):
        expected = [1, *range(1, 16), *range(16)]
        for register, physical in enumerate(expected):
            self.assertEqual(to_offset(selected_bank(register), 0x4000), physical * 0x4000)

    def test_invalid(self):
        for offset in (-1, 0x40000, False, 1.5):
            self.assertRaises(ValueError, from_offset, offset)
        for register in (-1, 32, True):
            self.assertRaises(ValueError, selected_bank, register)
        for pair in [(-1, 0x4000), (32, 0x4000), (0, -1), (0, 0x4000),
                     (1, 0x3FFF), (16, 0), (1, 0x8000), (1, 0xFFFF)]:
            self.assertRaises(ValueError, to_offset, *pair)

    def test_cli(self):
        for options, code, text in [('--selector 0 0x4000', 0, 'canonical=01:4000'),
                                    ('--logical 16 0x4000', 0, 'canonical=00:0000'),
                                    ('--offset 0x3fff', 0, 'mirror=10:7FFF'),
                                    ('--logical 0 0x4000', 2, 'wrong ROM window')]:
            result = subprocess.run([sys.executable, '-m', 'scripts.oni5', 'address', *options.split()],
                                    cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertIn(text, result.stderr if code else result.stdout)
