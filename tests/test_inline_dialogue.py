import unittest

from scripts.inline_dialogue import assemble, verify


class Inline(unittest.TestCase):
    raw = bytes.fromhex('57 01 02 7d 03 7f')
    lines = ['山林', '山']
    glyphs = ['外']*300 + ['山', '林']

    def build(self, raw=None, lines=None):
        return assemble('case01', raw or self.raw, 1, lines or self.lines, {'glyphs':self.glyphs})

    def test_readback(self):
        result, table = self.build()
        self.assertEqual(table, {1:300, 2:301})
        self.assertEqual(result, bytes.fromhex('57 01 02 7d 01 7f'))
        wrap = lambda b: b'X'+b+b'Y'
        self.assertEqual(verify('case01', wrap(self.raw), wrap(result), 1, 7,
                                self.lines, table, self.glyphs), 7)

    def test_wrong_fit_or_missing(self):
        for lines in [['山','林'], ['山林山','林'], ['山'*13,'林'], ['山河','林']]:
            with self.subTest(lines=lines), self.assertRaisesRegex(ValueError, 'case01'):
                self.build(lines=lines)

    def test_unknown_and_dynamic_source(self):
        for c in [0x7b, 0x7e, 0x7f, 0x80, 0x81]:
            with self.subTest(c=c), self.assertRaisesRegex(ValueError, 'case01'):
                self.build(bytes([0x57,c])+self.raw[2:])

    def test_corruption(self):
        result, table = self.build()
        for i, value in [(0,0), (1,2), (2,0x7f), (3,1), (4,0x80), (5,2), (6,0)]:
            changed = bytearray(result+b'Y')
            changed[i] = value
            with self.subTest(i=i), self.assertRaisesRegex(ValueError, 'case01'):
                verify('case01', self.raw+b'Y', changed, 0, 6, self.lines, table, self.glyphs)
