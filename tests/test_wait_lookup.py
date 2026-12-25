import json
import unittest
from unittest.mock import patch
from scripts.keyed_check import results
from scripts.combined_resources import ROOT,wait_source


class WaitLookup(unittest.TestCase):
    def setUp(self):
        self.rows=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']

    def test_collisions(self):
        src=wait_source(self.rows)
        self.assertEqual(src.count('    dw '),256)
        self.assertEqual(src.count('    dw WaitMiss'),218)

    def test_duplicate(self):
        self.rows[0]=dict(self.rows[1],group=self.rows[0]['group'])
        with self.assertRaises(ValueError):wait_source(self.rows)

    def test_wrong_mapping(self):
        self.rows[0]['bank'] ^= 1
        with self.assertRaises(ValueError):wait_source(self.rows)

    def test_incomplete(self):
        with self.assertRaises(ValueError):wait_source(self.rows[:-1])

    def test_inn_de_clobbered_before_restore(self):
        gateway=(30961,33,97,0,0,0x405,0,0xdfe0,0x8b)
        result=(30961,48,0x4100,0,0,0x7c0b,0,0xdfd4,0x70)
        with patch('scripts.keyed_check.reads',return_value=[gateway,result]), \
             patch('scripts.keyed_check.scan',return_value=({},{})):
            with self.assertRaisesRegex(ValueError,'BC/DE'):
                results(ROOT,ROOT,0x4100,[None],{})
