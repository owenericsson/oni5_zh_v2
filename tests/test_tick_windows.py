import unittest
from scripts.tick_windows import screen


class TickWindows(unittest.TestCase):
    def test_reserve_wake(self):
        self.assertEqual(screen([0,0],[100,100],[(0,20)],10,1),1)

    def test_no_late_catchup(self):
        self.assertEqual(screen([0],[15],[(0,9),(16,40)],10,0),0)

    def test_release_at_next_halt(self):
        self.assertEqual(screen([0,15],[20,60],[(0,30),(31,42)],10,1),2)

    def test_first_deadline(self):
        self.assertEqual(screen([0,0],[9,100],[(0,50)],10,0),0)
