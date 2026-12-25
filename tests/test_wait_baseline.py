import unittest

from scripts.wait_baseline import control, layout


class WaitBaseline(unittest.TestCase):
    native = bytes.fromhex('f088a7280676f088a720fbe1d1c1f1c9')
    helper = bytes.fromhex('f088a7c9')
    call = bytes.fromhex('cdfc00')

    def test_layout(self):
        base = b'\xff' * 0x4000
        probe = bytearray(base)
        probe[0xfc:0x100] = self.helper
        probe[0xd38:0xd3b] = self.call
        gaps = [(0xfc, 0x100)]
        layout(base, probe, gaps)
        with self.assertRaises(ValueError):
            layout(base, probe, [(0xfd, 0x100)])
        with self.assertRaises(ValueError):
            layout(base, probe[:-1], gaps)
        for pos in (0xfb, 0x100, 0xd37, 0xd3b, 0xd3e, 0x3fff):
            with self.subTest(pos=pos), self.assertRaises(ValueError):
                bad = probe.copy()
                bad[pos] = 0
                layout(base, bad, gaps)

    def test_wait_paths(self):
        control(self.native, self.helper, self.call)
        for pos, value in ((3, 0), (5, 0), (6, 0), (10, 0xfa)):
            with self.subTest(pos=pos), self.assertRaises(ValueError):
                bad = bytearray(self.native)
                bad[pos] = value
                control(bad, self.helper, self.call)

    def test_call_and_return(self):
        for helper, call in ((self.helper[2:], self.call), (self.helper[:-1], self.call),
                             (self.helper, bytes.fromhex('c3fc00')),
                             (self.helper, bytes.fromhex('cdfd00'))):
            with self.assertRaises(ValueError):
                control(self.native, helper, call)
