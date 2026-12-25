import unittest
from scripts.fixed_carry import solve


class FixedCarry(unittest.TestCase):
    def test_reserve_across_pages(self):
        old=({128:0,129:0},[3000,7000],[(0,2500),(3100,5600)],[])
        new=({128:8000,129:8000},[8100],[],[])
        result=solve([old],[new],[0],[0],{128,129},{128,129},1)
        self.assertEqual(result['advance'],[129])
        self.assertFalse(set(result['previous'])&set(result['advance']))

    def test_temporary_reference(self):
        old=({128:0,129:0},[3000,7000],[(0,2500),(3100,5600)],[(3500,{128,129})])
        new=({128:8000,129:8000},[8100],[],[])
        self.assertEqual(solve([old],[new],[0],[0],{128,129},{128,129},1),'capacity')
