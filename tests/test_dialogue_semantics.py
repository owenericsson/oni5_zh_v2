import unittest

from scripts.dialogue_semantics import controls, expansion


def row(pc, addr, value=0, sp=0xdffb, ret=0x16fc, bank=0):
    return (10,0x21,pc,value<<8,0,0,0,sp,ret,0,bank,addr)


class SemanticTests(unittest.TestCase):
    def test_hero_return(self):
        record = dict(record='synthetic',offset=0,next=3)
        rom = bytes([87,128,127])
        rows = [row(0x1751,2,128),row(0x1751,2,1,0xdff1,0x1747,12),
                row(0x173b,2),row(0x16fc,2,0,0xdffd,0x6e8b),row(0x1751,3,127)]
        self.assertEqual(expansion(rows,record,rom),[128])
        for bad in ([],[row(0x173b,3)]):
            with self.assertRaises(ValueError):
                expansion(rows[:2]+bad+rows[3:],record,rom)

    def test_wait_cursor(self):
        rows = [row(0x186a,2),row(0x18c4,2)]
        self.assertTrue(controls(rows)[0][-1])
        self.assertFalse(controls(rows[:1])[0][-1])
        for bad in (rows+[rows[-1]],rows[:1]+[row(0x18c4,3)]):
            with self.assertRaises(ValueError):
                controls(bad)
