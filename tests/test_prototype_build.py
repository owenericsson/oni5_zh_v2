"""Synthetic ROM bounds tests (no proprietary bytes required)."""
import unittest
from unittest.mock import patch
from scripts import prototype_build as pb


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.rom = bytearray([255])*pb.SIZE
        self.rom[0x147:0x149] = b'\x03\x03'
        self.rom[0x6e88:0x6e8b] = bytes.fromhex('cdf016')
        self.link = bytearray([255])*(pb.SIZE+0x4000)
        self.syms = {}
        for label, (lo,hi,_) in pb.LIMITS.items():
            self.syms[label] = lo
            self.syms[label+'End'] = hi
            self.link[lo:hi] = bytes(hi-lo)

    def layout(self):
        with patch.object(pb.json, 'loads',return_value={'rom':pb.digest(self.rom)}):
            return pb.layout(bytes(self.rom),bytes(self.link),self.syms)

    def test_mirrors_after_edit(self):
        output, _ = self.layout()
        self.assertEqual(output[0x46e88:0x46e8b], bytes(3))
        self.assertEqual(output[0x40000:0x44000],bytes(0x4000))
        self.assertTrue(pb.verify_rom(output).passed)

    def test_original_bytes(self):
        self.rom[0x6e89] ^= 1
        with self.assertRaisesRegex(ValueError,'source bytes'):
            self.layout()

    def test_overlap(self):
        with patch.dict(pb.LIMITS, {'Collision':(0x62,0x64,'ff')}):
            self.syms.update(Collision=0x62,CollisionEnd=0x64)
            with self.assertRaisesRegex(ValueError,'overlap'):
                self.layout()

    def test_bounds(self):
        self.syms['GatewayEnd'] += 1
        with self.assertRaisesRegex(ValueError,'bounds'):
            self.layout()

    def test_unowned(self):
        self.link[0x400] = 0
        with self.assertRaisesRegex(ValueError,'unclaimed'):
            self.layout()
