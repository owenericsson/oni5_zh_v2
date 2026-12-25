import unittest
from scripts.page_carry import spare


class Carry(unittest.TestCase):
    def test_temporary_reference_excluded(self):
        self.assertEqual(spare([(10,{128}),(11,{129}),(12,set())],10,{128,129,130}),{130})

    def test_only_before_window(self):
        self.assertEqual(spare([(9,{128}),(10,set())],10,{128}),{128})
