import unittest
from scripts.deadline_cost import suffix


class DeadlineCost(unittest.TestCase):
    def test_only_retries_count(self):
        rows=[(0,0x1d85,3),(12,0x1d87,3),(20,0x1d89,3),
              (32,0x1d85,0),(44,0x1d87,0),(52,0x1d89,0),(60,0x1d8b,0),
              (72,0x1d8c,0),(80,0x176e,0)]
        self.assertEqual(suffix(rows,0),(32,1,0))

    def test_reject_missing_poll_body(self):
        with self.assertRaisesRegex(ValueError,'poll'):
            suffix([(0,0x1d89,3),(12,0x1d85,3),(24,0x176e,0)],0)
