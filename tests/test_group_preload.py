import unittest

from scripts.group_preload import deficit, references, samples


class Preload(unittest.TestCase):
    def test_prefix_not_final_balance(self):
        self.assertEqual(deficit([1016,500,375,2000],[1152,0,1152,0]),3)
        with self.assertRaises(ValueError):
            deficit([1],[])

    def test_both_maps_and_tall_sprite(self):
        maps = bytes([128])+bytes(2046)+bytes([183])
        self.assertEqual(references((0,)*6+(4,maps,bytes([0,0,131,0]))),{128,130,131,183})

    def test_control_only_prefix(self):
        rows = [(1,pc,i,v,4,8) for i,(pc,v) in enumerate([
            (0x6e88,0),(0x174e,0),(0x1751,124),(0x174e,0),(0x1751,128),
            (0x1774,0),(0x174e,0),(0x1751,127),(0x6e8b,0)])]
        sample, = samples(rows,{(4,8):('test',[])})
        self.assertEqual((sample[3][2],sample[-1]),(3,(124,)))
