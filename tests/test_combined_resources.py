import unittest

from scripts.combined_resources import expand, fixed_gaps
from scripts.prototype_resources import planes, batch


class CombinedResources(unittest.TestCase):
    def test_fixed_gaps(self):
        limits = {'a':(1,10,'ff'),'b':(4,8,'ff'),'hook':(12,15,'cd0000')}
        symbols = dict(a=1,aEnd=4,b=4,bEnd=6,hook=12,hookEnd=14)
        self.assertEqual(fixed_gaps(symbols,limits),[(6,10)])
        with self.assertRaises(ValueError):
            fixed_gaps(dict(symbols,bEnd=9),limits)

    def test_planes(self):
        tile = bytes(n//2 for n in range(16))
        expected = [(0x8b70,tile)]
        binary = batch([(0x8b70,planes(tile))])
        self.assertEqual(expand(binary,0,mono=True),(expected,len(binary)))
        self.assertEqual(expand(b'\xb7\0'+bytes(55*8)+planes(tile),0,2),(expected,2))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            planes(bytes(range(16)))
        with self.assertRaises(ValueError):
            expand(b'\xb8\0',0,2)
        with self.assertRaises(ValueError):
            expand(batch([(0x8800,bytes(16))]),0,mono=True)
