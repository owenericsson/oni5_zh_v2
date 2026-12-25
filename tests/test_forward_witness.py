import unittest

from scripts.forward_witness import differences


class ForwardWitness(unittest.TestCase):
    def test_one_frame_and_register_drift(self):
        row = (12061,33,0x1751,0x6040,1025,257,53251,57329,5959,1,12,14137,1,135,258)
        for i in (0,4,7,11,13):
            other = list(row)
            other[i] += 1
            result = differences([row],[tuple(other)])
            self.assertEqual(result,{} if i==13 else {'0x1751':(1,(12061,other[0]))})
        with self.assertRaises(ValueError):
            differences([row],[])
