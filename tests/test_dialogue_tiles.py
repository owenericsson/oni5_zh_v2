import hashlib
import unittest

from scripts.dialogue_tiles import pack, compose


class TestGroup(unittest.TestCase):
    def test_rebuild(self):
        font = {c: hashlib.sha256(c.encode()).digest()[:18] for c in '甲乙丙'}
        page = ('甲乙丙', '甲乙', '甲乙丙', '甲')
        result = pack('demo', page, font)
        self.assertEqual(result.rows[0], result.rows[2])
        for text, (a,b) in zip(page, result.rows, strict=True):
            self.assertEqual(tuple(result.patterns[i] for i in a+b), compose(font[c] for c in text))

    def test_guards(self):
        page = ('abcdefghijkl', 'mnopqrstuvwx')
        font = {c: hashlib.sha256(c.encode()).digest()[:18] for c in ''.join(page)}
        with self.assertRaisesRegex(ValueError, 'demo: group requires'):
            pack('demo', page, font)
        with self.assertRaisesRegex(ValueError, 'demo: missing glyphs'):
            pack('demo', ['甲'], font)
