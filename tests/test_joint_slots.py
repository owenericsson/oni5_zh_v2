import unittest
from scripts.joint_slots import available,rank,reserve_bound


class Joint(unittest.TestCase):
    def test_disjoint_bound(self):
        self.assertEqual(reserve_bound(set(range(56)),set(range(34)),51),5)
        self.assertEqual(reserve_bound({1,2,3},{3,4},3),1)
        self.assertEqual(reserve_bound({1,2,3},{4},1),1)
        with self.assertRaises(ValueError):reserve_bound({1},{2},2)

    def test_last_owner_wins(self):
        case=('a',{128:1,129:7,130:3},[10],[],5)
        tables={'a':[128,129]}
        self.assertEqual([available(s,case,tables) for s in range(128,131)],[5,7,3])
        self.assertEqual(rank({128,129,130,131},[case],tables),[130,128,129])
