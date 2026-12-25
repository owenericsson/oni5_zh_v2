import unittest

from scripts.box_phase import same_line


class Phase(unittest.TestCase):
    def test_whole_scanline_excluded(self):
        self.assertEqual(same_line(114),(1,227))
        self.assertLess(same_line(1856)[1],same_line(3424)[0])
