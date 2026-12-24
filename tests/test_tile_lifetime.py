import unittest
from scripts.tile_lifetime import FRAME, addresses, ranges, scene, shop_fields


def frame(slot=128, flags=1, mode=1):
    pattern = bytearray(384)
    pattern[slot] = flags
    return FRAME.pack(pattern, bytes(384), bytes(384), bytes(2048), bytes(8),
                      bytes(5), bytes(64), bytes(64), mode, bytes(2048))


class TileLifetime(unittest.TestCase):
    def test_physical(self):
        self.assertEqual(addresses([383,128,129,0]), '8000,8800-8810,97F0')
        self.assertEqual(ranges([]), [])

    def test_gaps(self):
        data = frame()+frame(205)+frame(192)+frame()+frame(184)+frame()
        self.assertEqual(scene(data,'chain',1,6)['quiet'], [[2,3],[5,5]])

    def test_alias_and_committed_store(self):
        for flags in (2,4,8,9):
            with self.subTest(flags=flags), self.assertRaisesRegex(ValueError,'8800'):
                scene(frame(flags=flags),'chain',1,1)
        self.assertEqual(scene(frame(12,8),'chain',1,1)['writes'],'80C0')

    def test_mode_and_missing_rows(self):
        with self.assertRaisesRegex(ValueError,'unsigned'):
            scene(frame(mode=3),'chain',1,1)
        with self.assertRaisesRegex(ValueError,'overlap'):
            scene(frame(),'scroll',1,1)

    def test_fields_wrap_and_digit_fence(self):
        maps = bytearray(2048)
        maps[31] = 128
        maps[:6] = bytes([129,192,128,129,130,131])
        self.assertEqual(shop_fields([199,240,248,0,0],maps), [[2,0,2,1,4],[2,3,4,2,6]])
        with self.assertRaises(ValueError):
            shop_fields([199,240,249,0,0],maps)
