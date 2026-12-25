import unittest

from scripts.restore_source import BASE, SAMPLE, SIZE, STORE, TAIL, audit, decode, samples


class RestoreSourceTests(unittest.TestCase):
    def test_literal_then_overlapping_copy(self):
        # 11 00: literal x1; 0 0 00: copy three at distance one.
        stream = bytes.fromhex('8000 c0 5a')
        self.assertEqual(decode(stream, 0, 4),
                         (b'ZZZZ', [0x4003, BASE, BASE+1, BASE+2], 8))
        self.assertEqual(decode(stream, 0, 3)[0], b'ZZZ')

    def test_two_byte_copy(self):
        # 11 01 00: literal x2; 10 1: copy two at distance two.
        self.assertEqual(decode(bytes.fromhex('8001 d2 80 41 42'), 0, 4),
                         (b'ABAB', [0x4004, 0x4005, BASE, BASE+1], 9))

    def test_reject_malformed_stream(self):
        for raw, message in [('8000 00', 'back-reference'), ('8000 c0', 'literal'),
                             ('8000 c0 41', 'overflow')]:
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, message):
                decode(bytes.fromhex(raw), 0, 5)

    def test_transient_snapshot_and_missing_coverage(self):
        pool = bytes(SIZE)
        sample = SAMPLE.pack(1, 0x174e, 0, 0, 0, 0, 0, b'', b'', pool)
        with self.assertRaisesRegex(ValueError, 'snapshot #2'):
            samples(sample + sample[:-1] + b'X' + sample, pool, 3)
        with self.assertRaisesRegex(ValueError, 'coverage'):
            samples(sample, pool, 2)

    def test_same_value_write_after_reload_is_not_quiet(self):
        row = STORE.pack(384, 0, BASE, 0, *([0]*13), bytes(12))
        with self.assertRaisesRegex(ValueError, 'unexpected write frame 384'):
            audit(row+bytes(TAIL), 'sgb', bytes(SIZE), [])
