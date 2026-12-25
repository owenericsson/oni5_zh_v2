from types import SimpleNamespace
import unittest
from scripts.exit_cost import START,budget


class Exit(unittest.TestCase):
    def test_live_until_overwrite(self):
        span=SimpleNamespace(stop=0,owned_cells={2})
        rows=[(0,START,0,0),(1,START+2,0,0),(5000,START+3,0,0)]
        self.assertEqual(budget(span,rows),('uncleared',0))
        self.assertEqual(budget(span,rows+[(5100,1,2,128)]),('reuse first',0))

    def test_only_complete_gaps(self):
        span=SimpleNamespace(stop=0,owned_cells=set())
        rows=[(0,START,0,0),(1,START+2,0,0),(1505,START+3,0,0),(1600,1,2,128)]
        self.assertEqual(budget(span,rows),('gap',1))
