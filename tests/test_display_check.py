import unittest
from scripts.dialogue_tiles import Group
from scripts.display_check import stages
from scripts.confirm_check import compare
from scripts.exit_check import outside, SIZE


class DisplayTest(unittest.TestCase):
    def test_frame_edges(self):
        for y in (8,88):
            data=bytearray(SIZE)
            for row in range(y,y+48):
                data[row*160+8:row*160+152]=bytes([1])*144
            self.assertEqual(outside(data,y),bytes(SIZE-144*48))
            for x,row in [(7,y),(152,y+47),(8,y-1),(151,y+48)]:
                data[row*160+x]=1
                self.assertIn(1,outside(data,y))
                data[row*160+x]=0

    def test_confirmations_are_not_group_counts(self):
        original=[(10,42),(30,50)]
        self.assertEqual(compare(original,[(10,42),(70,50)]),{0:1,40:1})
        for bad in (original[:-1],original[::-1],original*2,[(10,42),(30,42)]):
            with self.assertRaises(ValueError):compare(original,bad)

    def test_half_glyph_and_scroll(self):
        patterns=tuple(bytes([b])*16 for b in (255,129,15,240))
        rows=tuple(((j,j,j),(j,j,j)) for j in range(4))
        images=list(stages(Group('synthetic',patterns,rows)))
        self.assertEqual(len(images),10)
        self.assertEqual(images[1][:13],bytes(12)+b'\xff')
        self.assertNotIn(images[1][:8]+images[0][8:],images)
        self.assertEqual(images[7],images[6][16*144:]+b'\xff'*(16*144))
        self.assertNotIn(images[6][:144]+images[7][144:],images)
