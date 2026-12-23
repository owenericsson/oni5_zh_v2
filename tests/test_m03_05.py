import json
import unittest

from scripts.crosscheck import BASE, OUT, ROOT, lists, scripts


class Crosscheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta, *rows = map(json.loads, OUT.read_bytes().splitlines())
        cls.rows = {r['id']: r for r in rows}
        if len(cls.rows) != len(rows):
            raise AssertionError('duplicate IDs')

    def test_bidirectional(self):
        rows = self.rows
        static = [r for r in rows.values() if 'roots' in r]
        self.assertEqual(len(static), 1092)
        self.assertEqual(sum(len(x['roots']) > 1 for x in static), 57)
        expected = set()
        gaps = set()
        empty = set()
        for group in ('0C','0D','0E','0F'):
            for row in map(json.loads, (ROOT/f'data/map-events/{group}.jsonl').read_bytes().splitlines()):
                if 'id' not in row:
                    continue
                if not row['text']:
                    empty.add(row['id'])
                gaps.update(g['id'] for g in row['gaps'])
                expected.update((row['id'], BASE+p, q-p+1) for p, q in row['text'])
        self.assertEqual(expected, {(root, r['offset'], r['length']) for r in static for root in r['roots']})
        self.assertEqual(len(expected), 1396)
        self.assertEqual(empty, {k for k,r in rows.items() if r['kind']=='no-text-root'})
        self.assertEqual(gaps, {k for k,r in rows.items() if r['kind']=='pending'})
        candidates = json.loads((ROOT/'data/map-events/index.json').read_text())['candidates']
        self.assertEqual(candidates, {k:r['offset']-BASE for k,r in rows.items() if r['kind']=='candidate'})
        self.assertEqual({(k, r['ref']) for k,r in rows.items() if r['kind']=='matched'},
                         {(k, s['id']) for s in static for k in s['hits']})
        for r in static:
            self.assertEqual(r['kind']=='observed', bool(r['hits']))

    def test_replay_partition(self):
        for model in ('dmg','sgb'):
            rows = [r for k,r in self.rows.items() if k.startswith(model+'-')]
            self.assertEqual(sum(r.get('reads', 0) for r in rows), 2108+111)
            self.assertEqual(len([r for r in rows if r['kind']=='matched']), 7)
            extra = [r for r in rows if r['kind']=='event-only']
            self.assertEqual(len(extra), 35)
            self.assertEqual({r['offset']//16384 for r in extra}, {4,8})
            self.assertEqual({r['stage'] for r in rows if r.get('ref')=='EV-57-0EE7'}, {'talk','again'})

    def test_raw_byte_is_not_dispatch(self):
        rom = bytearray(0x8000)
        rom[0x4000] = 0x57
        pair = [(1,1,0x2030,0x46,0,0,0,0x4000,0), (1,1,0x2031,0,0,0x5700,0,0x4000,0)]
        self.assertEqual(list(scripts(pair, rom)), [])
        with self.assertRaisesRegex(ValueError, 'incomplete event'):
            list(scripts(pair+[(1,1,0x6e88,0,0,0,0,0,0)], rom))

    def test_list_must_terminate(self):
        pair = [(1,1,0x1934,0xd365,0,0,0x1234), (1,1,0x1935,0xd366,0,0,0x1234)]
        with self.assertRaisesRegex(ValueError, 'unterminated'):
            list(lists(pair, b''))
        with self.assertRaisesRegex(ValueError, 'unpaired'):
            list(lists(pair[:1], b''))
