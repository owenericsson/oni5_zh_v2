import unittest
from unittest.mock import patch
from pathlib import Path
from scripts.cycle_check import align_edge,coverage_ok
from scripts.advance_check import extend
from scripts.probe_check import keys_between
from scripts.transfer_check import shift_pulse


class InputRange(unittest.TestCase):
    def test_reentry_is_not_another_unique_group(self):
        keys=[{'group':name} for name in 'abc']
        self.assertTrue(coverage_ok(set('aba'),keys,False))
        self.assertFalse(coverage_ok(set('aba'),keys,True))
        self.assertFalse(coverage_ok(set('abd'),keys,True))
        self.assertTrue(coverage_ok(set('abac'),keys,True))

    def test_hold_changes_only_release_and_preserves_idle_gap(self):
        original=bytes([0,1,16,0,16,1,0,0,0,1,16,1])
        held=extend(original,2,1)
        self.assertEqual(held[::2],bytes([0,16,16,16,0,16]))
        self.assertEqual(held[1::2],original[1::2])
        with self.assertRaises(ValueError):extend(original,2,2)

    def test_alignment_requires_matching_column_cursor(self):
        def column(frame,cursor):return (frame,0,0x176e,*([0]*8),cursor)
        stream=bytes([0,1]+[16,0]*6+[0,0]*20)
        old=[column(6,5),column(7,5)]
        with patch('scripts.keyed_check.reads',side_effect=[old,[column(7,5),column(18,5)]]):
            self.assertEqual(align_edge(stream,Path('base'),Path('test')),shift_pulse(stream,2,3))
        with patch('scripts.keyed_check.reads',side_effect=[old,[column(7,6)]]):
            with self.assertRaisesRegex(ValueError,'cursor'):
                align_edge(stream,Path('base'),Path('test'))

    def test_move_whole_pulse_without_merging_or_changing_samples(self):
        original=bytes([0,1,16,0,16,1,0,0,0,1,16,1])
        moved=shift_pulse(original,2,1)
        self.assertEqual(moved[::2],bytes([0,0,16,16,0,16]))
        self.assertEqual(moved[1::2],original[1::2])
        with self.assertRaises(ValueError):
            shift_pulse(original,2,2)

    def test_exclude_next_frame_and_capture_flags(self):
        stream = bytes([0,1,0,0,16,1])
        self.assertEqual(keys_between(stream,1,2),bytes(2))
        self.assertEqual(keys_between(stream,3,3),bytes([16]))
        with self.assertRaises(ValueError):
            keys_between(stream,0,1)
