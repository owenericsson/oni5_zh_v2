import unittest
from scripts.open_ceiling import ceiling


class Opening(unittest.TestCase):
    def test_expiry(self):
        self.assertEqual(ceiling([0,0],[17,100],[(0,100)],0),16)

    def test_split(self):
        self.assertEqual(ceiling([0,30],[30,90],[(0,30),(30,90)],6),24)
