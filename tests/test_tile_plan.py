import unittest

from scripts.glyph_index import ROOT, pack
from scripts.tile_plan import Shortage, Stage, compose, plan, study


A, B, C = (bytes([n])*16 for n in (1, 2, 3))
X, Y, Z = 0x8800, 0x8810, 0x8820


class TilePlanTests(unittest.TestCase):
    def test_bit_planes_and_odd_width(self):
        rows = [[((i+1)*0x145 + y*7) & 4095 for y in range(12)] for i in range(3)]
        tiles = compose(map(pack, rows))
        self.assertEqual(len(tiles), 10)
        for y in range(16):
            for x in range(40):
                t = tiles[y//8*5+x//8]
                color = sum(((t[y%8*2+p] >> (7-x%8)) & 1) << p for p in range(2))
                ink = 2 <= y < 14 and x < 36 and rows[x//12][y-2] & (1 << (11-x%12))
                self.assertEqual(color, 3 if ink else 0, (x, y))

    def test_same_glyph_pair_reuses_across_shared_edges(self):
        glyph = pack([0xabc]*12)
        half = compose([glyph]*2)
        tiles = compose([glyph]*4)
        self.assertEqual(tiles, half[:3]*2 + half[3:]*2)
        s = Stage('same', tiles, 10, 20, 9)
        slots = range(X, X+16*len(set(tiles)), 16)
        step, = plan([s], slots)
        self.assertEqual(step.write_bytes, 16*len(set(tiles)))
        self.assertEqual(tuple(dict(step.loads)[a] for a in step.refs), tiles)
        with self.assertRaisesRegex(Shortage, 'same: .*gap=1'):
            plan([s], slots[:-1])

    def test_full_group_first_and_deterministic(self):
        group = [Stage('one', (A,A), 10, 30, 9), Stage('two', (B,A), 13, 14, 12)]
        first, second = plan(group, [Y,X])
        self.assertEqual(first.loads, ((X,A),(Y,B)))
        self.assertEqual(second.refs, (Y,X))
        self.assertEqual(second.loads, ())
        self.assertEqual(second.restore_after, 30)
        self.assertEqual(second.restore_bytes, 32)
        self.assertEqual(plan(group, [X,Y]), (first,second))

    def test_preload_through_last_read_inclusive(self):
        old = Stage('old', (A,B), 10, 20, 8)
        for load in (8,9,10,20):
            with self.subTest(load=load), self.assertRaisesRegex(Shortage, 'next: .*gap=1 live=2'):
                plan([old, Stage('next', (B,C), 22, 30, load)], [X,Y])

    def test_incremental_at_release_and_return(self):
        stages = [Stage('old', (A,B), 10, 20, 9), Stage('new', (C,B), 22, 30, 21),
                  Stage('back', (B,A), 32, 40, 31)]
        steps = plan(stages, [X,Y])
        self.assertEqual([s.loads for s in steps], [((X,A),(Y,B)), ((X,C),), ((X,A),)])
        vram = {X:B, Y:C}
        snapshot = vram.copy()
        for frame in range(9, 41):
            for step in steps:
                if step.load == frame:
                    vram.update(step.loads)
            for stage, step in zip(stages, steps):
                if stage.start <= frame <= stage.end:
                    self.assertEqual(tuple(vram[a] for a in step.refs), stage.tiles)
        for a in steps[-1].restore:
            vram[a] = snapshot[a]
        self.assertEqual(vram, snapshot)

    def test_shared_references_extend_lifetime(self):
        group = [Stage('old', (A,B), 10, 20, 8), Stage('keep', (B,), 14, 30, 13),
                 Stage('next', (A,C), 22, 30, 21)]
        with self.assertRaisesRegex(Shortage, 'next: .*gap=1 live=1'):
            plan(group, [X,Y])

    def test_animation_neither_load_nor_restore(self):
        group = [Stage('dialogue', (A,B), 10, 20, 8)]
        writes = [(12, X+15), (12, X+7), (19, 0x9801)]
        step, = plan(group, [X,Y,Z], writes=writes)
        self.assertEqual(step.refs, (Y,Z))
        self.assertEqual(step.restore, (Y,Z))
        with self.assertRaisesRegex(Shortage, 'gap=1 .*blocked=1') as err:
            plan(group, [X,Y], writes=writes)
        self.assertEqual(err.exception.blocked, (X,))

    def test_reject_bad_ownership_and_timings(self):
        s = Stage('one', (A,), 3, 4, 2)
        for slots in ([X,X], [X+1], [0x8b80], [0x8000], [0x9800], []):
            with self.subTest(slots=slots), self.assertRaises(ValueError):
                plan([s], slots)
        for group in ([s,s], [Stage('late', (B,), 3,4,3)], [Stage('bad', (b'x',), 3,4,2)],
                      [s,Stage('reorder', (B,), 5,6,1)], []):
            with self.assertRaises(ValueError):
                plan(group, [X,Y])
        for glyphs in ([], [bytes(19)], [bytes(18)]*13):
            with self.assertRaises(ValueError):
                compose(glyphs)

    @unittest.skipUnless((ROOT/'local/m04/fusion12.zip').is_file(), 'local checked font required')
    def test_fusion_12(self):
        stats = study()
        observed = {k:(v['positions'], v['unique'], v['gap']) for k,v in stats.items()}
        self.assertEqual(observed, {'short':(34,31,0), 'repeat':(82,26,0), 'branch':(66,61,5),
                                    'long':(66,63,7), 'full':(82,79,23)})
