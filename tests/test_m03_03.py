import json
import unittest

from scripts.event_codec import (BASE, END, FORWARD, HERO, ROOT, compare,
                                 decode, encode, expand)


class EventEncoding(unittest.TestCase):
    def test_glyphs_and_controls(self):
        for op, table in FORWARD.items():
            self.assertEqual(len(table), len(set(table.values())))
            for code in range(256):
                tail = b'' if op is None or code == 127 else b'\x7f'
                raw = bytes([code])+tail
                if code in table:
                    self.assertEqual(encode(decode(raw, op, 0, 'test'), op), raw)
                else:
                    with self.assertRaisesRegex(ValueError, 'test unknown'):
                        decode(raw, op, 0, 'test')

    def test_known_kana_and_diacritics(self):
        sample = bytes.fromhex('09 0e 60 6a 6f 74 78 4d 40 49')
        self.assertEqual(''.join(v for _, v in decode(sample, None, 0, 'kana')), 'あかがだぱばぼ　09')
        self.assertEqual(encode((('glyph', 'き'), END), 87), b'\x0f\x7f')

    def test_control_context_and_position(self):
        self.assertEqual(decode(b'\x7d\x7f', 87, 0, 'a')[0], ('control', 'line'))
        self.assertEqual(decode(b'\x7d\x7f', 95, 0, 'b')[0], ('control', 'row'))
        for raw, pos in [(b'\x00\x7b\x7f', '30001'), (b'\x7f\x7f', '30000'),
                         (b'\x00', '30001'), (b'\x09\xd6\x7f', '30001')]:
            with self.assertRaisesRegex(ValueError, 'EV-test .*'+pos):
                decode(raw, 87, BASE, 'EV-test')
        with self.assertRaises(ValueError):
            encode((('control', 'row'), END), 87)
        with self.assertRaises(ValueError):
            encode((HERO,), None)

    def test_same_display_different_sources(self):
        raw = bytes.fromhex('80 a9 aa 7f')
        tokens = decode(raw, 87, 0, 'refs')
        self.assertEqual(tokens, (HERO, ('macro', 41), ('macro', 42), END))
        shared = (('glyph', 'か'),)
        for hero in [shared, (('glyph', 'あ'), ('glyph', 'ば'))]:
            self.assertEqual(tuple(expand(tokens, {41: shared, 42: shared}, hero)),
                             hero+shared+shared+(END,))
            self.assertEqual(encode(tokens, 87), raw)

    def test_first_difference_and_truncation(self):
        for data in (b'\x00', b'\x00\x01'):
            with self.assertRaisesRegex(ValueError, 'sample difference at ROM 30EE9'):
                compare('sample', 0x30ee8, b'\x00\x7f', data)

    def test_audit_scope(self):
        header, *rows = [json.loads(line) for line in (ROOT/'data/event-roundtrip.jsonl').read_text().splitlines()]
        self.assertEqual(len(rows), len({row[0] for row in rows}))
        self.assertEqual(sum(row[2] for row in rows), 35781)
        self.assertEqual(len(rows), 1179)
        self.assertEqual(header['differences'], 0)
        expected = set()
        for group in ('0C','0D','0E','0F'):
            for line in (ROOT/f'data/map-events/{group}.jsonl').read_text().splitlines():
                row = json.loads(line)
                for p, q in row.get('text', []):
                    expected.add((row['id'], BASE+p, q-p+1))
        self.assertEqual(expected, {(root, pos, size) for _, pos, size, _, roots in rows for root in roots})
        self.assertEqual(len(expected), 1396)
        self.assertEqual({key for key, *_, roots in rows if not roots},
                         {'POINTERS'} | {f'DICT-{n:02X}' for n in range(86)})
