import unittest
from scripts.cross_check import verify


class CrossCheck(unittest.TestCase):
    def run_pair(self,extra):
        rows=[]
        for n,t in [(1,0),(2,20)]:
            rows.extend([(t,0,n,10,bytes(2048)),(t+2,0x8800,3,20,None),
                         (t+3,0,n,11,bytes(2048)),(t+5,0x9800,128,21,None),
                         (t+8,0x9800,0,21,None),(t+10,0x8800,0,20,None),
                         (t+11,0,n,12,bytes(2048))])
        return verify(sorted(rows+extra),[1,2],{1:[(0,3)],2:[(0,3)]},[10,11,12])

    def test_margins(self):
        self.assertEqual(self.run_pair([]),(4,(2,9,12,3,2)))

    def test_transient_faults_even_with_clean_final_map(self):
        for t,reason in [(1,'early'),(12,'gap'),(30.5,'stale')]:
            with self.assertRaisesRegex(ValueError,reason):
                self.run_pair([(t,0x9801,128,21,None),(t+0.1,0x9801,0,21,None)])
        with self.assertRaisesRegex(ValueError,'live overwrite'):
            self.run_pair([(6,0x8800,4,20,None)])
