import unittest
from scripts.reuse_check import overlap


class HandoffTest(unittest.TestCase):
    def test_changed_last_byte_excludes_same_pattern(self):
        self.assertEqual(overlap({0:b'a',16:b'b'},{0:b'a',32:b'b'},bytes(48),bytes(15)+b'x'+bytes(32)),(1,1,0))

    def test_same_slot_does_not_mean_same_pattern(self):
        self.assertEqual(overlap({0:b'a',16:b'b'},{0:b'a',16:b'c'},bytes(32),bytes(32)),(2,0,1))
