import unittest
from scripts.scroll_witness import check_patterns


class ScrollLifetime(unittest.TestCase):
    def test_premature_release_and_late_restore(self):
        original = bytes(32)
        tile = bytes([3])*16
        loaded = bytes(16)+tile
        schedule = [(16,tile,1759,2814)]
        for n in (1759,2805,2813):
            check_patterns(original,loaded,schedule,n,'dmg')
            with self.assertRaisesRegex(ValueError,f'{n} pattern 8010'):
                check_patterns(original,original,schedule,n,'dmg')
        for n in (1758,2814):
            check_patterns(original,original,schedule,n,'sgb')
            with self.assertRaisesRegex(ValueError,f'{n} pattern 8010'):
                check_patterns(original,loaded,schedule,n,'sgb')
