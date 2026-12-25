import unittest
from scripts.clock_floor import floor


class Clock(unittest.TestCase):
    def test_div_phase(self):
        self.assertEqual(floor(0x20d3d,0x0500fcfe),1280)
        self.assertEqual(floor(0x30d3d,0x0500fcff),0)

    def test_vblank(self):
        self.assertEqual(floor(0xd3d,0x058ffc00),0)
        self.assertEqual(floor(0xd3d,0x0590fc00),153*456)

    def test_reject_other_frequency(self):
        with self.assertRaises(ValueError):floor(0xd3d,0x0500fd00)
