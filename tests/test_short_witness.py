import unittest

from scripts.short_witness import expected, LINES, transition


class Reveal(unittest.TestCase):
    def test_identity_and_first_fetch(self):
        self.assertEqual(LINES['Hero'][0], '琥金丸')
        glyphs = {c: b'\xff'*18 for c in ''.join(LINES['Hero'])}
        for model in ('dmg', 'sgb'):
            for frame, count in [(18447,0),(18448,2),(18458,2),(18459,3),
                                 (18466,3),(18467,5),(18478,5),(18479,7)]:
                region = expected(frame,model,glyphs,'Hero')
                self.assertEqual(region[::4].count(0), 144*count)

    def test_wipe_fetches(self):
        text = bytes([1])*27648
        previous = bytes([2])*27648
        following = bytes([3])*27648
        original = following[:32]+previous[32:]
        self.assertEqual(transition(original,previous,following,text),following[:32]+text[32:])
