import unittest

from scripts.prior_wait import unused, SLOTS, guard_counts


class WaitReferences(unittest.TestCase):
    def test_guard_aliases_before_switch(self):
        key = (33,0xdff3,0x18c4,4,100)
        self.assertEqual(guard_counts({key},[key,(*key[:2],0x59c4,4,100),
                                              (*key[:3],12,100),(*key[:4],101)]),[3,2,1])

    def test_both_maps_and_tall_sprites(self):
        maps = bytes([128])+bytes(2046)+bytes([183])
        oam = bytes([0,0,131,0])*40
        self.assertEqual(unused((0,0,0,4,maps,oam)),SLOTS-{128,183,130,131})
        self.assertEqual(unused((0,0,0,0,maps,oam)),SLOTS-{128,183,131})
