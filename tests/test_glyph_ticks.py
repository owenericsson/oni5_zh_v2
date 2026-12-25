import unittest
from scripts.glyph_ticks import split
from scripts.dialogue_tiles import Group


class GlyphTests(unittest.TestCase):
    def test_shared_live_slot(self):
        group=Group('synthetic',(bytes(16),bytes([15])*16),())
        refs=bytes([0,1,0,1,0,1])
        (_,[(g,_,row)]),=split([(None,[(group,1,[refs,b'',b''])])])
        self.assertEqual(row,[bytes([0,1,0,2]),bytes([0,1]),b''])
        self.assertEqual(row[0].mask,(3,))
        self.assertEqual(g.patterns[2],g.patterns[1])

    def test_extra_and_bounds(self):
        group=Group('synthetic',(bytes(16),),())
        def ticks(row):return list(split([(None,[(group,1,row)])]))[0][1][0][2]
        self.assertTrue(ticks([bytes(6)])[-1].extra)
        for invalid in ([bytes(6)]*2,[bytes(4)]*56,[bytes(2)]):
            with self.assertRaises(ValueError):ticks(invalid)
