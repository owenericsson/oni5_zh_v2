import json
import unittest

from scripts.map_events import ROOT, digest, directory, walk


def script(hex_bytes):
    blob = bytes.fromhex(hex_bytes)
    return walk(blob, {1: (0, 0, [0], len(blob))}, 1, 1)


class ControlFlow(unittest.TestCase):
    def test_unknown_before_text(self):
        row = script('61 00 e2 57 01 7f 00')
        self.assertEqual(row['text'], [])
        self.assertEqual(row['gaps'], [dict(id='Q-M01-E01-0002-unknown-E2', at=2, reason='unknown-E2')])

    def test_sibling_survives_unknown(self):
        row = script('38 11 03 00 e2 57 01 7f 00')
        self.assertIn((0, 'flag:011=1', 5), row['edges'])
        self.assertIn((0, 'flag:011=0', 4), row['edges'])
        self.assertEqual(row['text'], [(5, 7)])
        self.assertEqual(row['gaps'][0]['at'], 4)

    def test_call_and_return(self):
        row = script('02 03 00 00 57 00 7f 03')
        self.assertIn((7, 'return', 3), row['edges'])
        self.assertEqual(row['text'], [(4, 6)])

    def test_backward_loop(self):
        self.assertEqual(script('04 ff ff')['edges'], [(0, 'jump', 0)])

    def test_truncation(self):
        for stream in ['57 01', '30 00', '0e 01 ff', '53 00', '07 01', '64 01']:
            with self.subTest(stream=stream):
                self.assertEqual(script(stream)['gaps'][0]['at'], 0)

    def test_pointer_and_operand_are_not_text(self):
        data = bytearray(0x260)
        data[2:4] = b'\x50\x02'
        data[0x255:0x25a] = bytes.fromhex('57 02 61 57 00')
        maps = directory(data)
        self.assertEqual(maps[1][2], [0x257])
        self.assertEqual(walk(data, maps, 1, 1)['text'], [])
        data[0x255] = 0x58
        with self.assertRaisesRegex(ValueError, 'pointer boundary'):
            directory(data)

    def test_case_default_to_end(self):
        row = script('07 06 00 ff ff 00 00 e2 e2 00')
        self.assertIn((0, 'default', 9), row['edges'])
        self.assertFalse(row['gaps'])

    def test_substream_not_linear_text(self):
        row = script('06 06 01 03 ff 57 01 7f 00')
        self.assertEqual(row['text'], [])
        self.assertEqual(row['gaps'][0]['at'], 5)
        self.assertIn((0, 'after-actors', 8), row['edges'])


class MapInventory(unittest.TestCase):
    def test_frozen_batches_without_rom(self):
        folder = ROOT/'data/map-events'
        index = json.loads((folder/'index.json').read_text())
        ids, questions, seen = set(), set(), set()
        for group, meta in index['groups'].items():
            blob = (folder/f'{group}.jsonl').read_bytes()
            self.assertEqual(digest(blob), meta['sha256'])
            rows = [json.loads(line) for line in blob.splitlines()]
            expected = set()
            for row in rows:
                if 'map' in row:
                    number = row['map']
                    self.assertNotIn(number, seen)
                    seen.add(number)
                    self.assertIn(number, meta['maps'])
                    self.assertEqual(12+row['header']//0x4000, int(group, 16))
                    expected.update(f'M{number:02X}-E{i+1:02X}' for i in range(row['count']))
                else:
                    self.assertNotIn(row['id'], ids)
                    ids.add(row['id'])
                    for gap in row['gaps']:
                        self.assertNotIn(gap['id'], questions)
                        questions.add(gap['id'])
            self.assertEqual(expected, {r['id'] for r in rows if 'id' in r})
            self.assertEqual(len(expected), meta['events'])
        self.assertEqual(set(range(256))-seen, set(index['empty_slots']))
        self.assertEqual((len(seen), len(ids), len(questions)), (64, 1088, 286))
        self.assertEqual(index['raw_57'], index['inline_57']+len(index['pointer_bytes_57'])+len(index['candidates']))
