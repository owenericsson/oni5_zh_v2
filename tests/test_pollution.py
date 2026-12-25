import struct
import unittest
from scripts.pollution_check import audit


def marker(pc,mask=0):
    return struct.pack('<6I',1,0,1,pc,mask&0xffffffff,mask>>32)+bytes(2048)


def write(addr,value,src=0,col=0):
    return struct.pack('<6I',1,addr,value,0x19fe,src,col)


class Pollution(unittest.TestCase):
    def replay(self,source=0x9800,mask=0):
        trace=marker(1)+marker(2)+write(0x9800,128,col=2)+write(0x9820,128,source)
        trace+=write(0x9800,0)+write(0x9820,0)+marker(3,mask)
        return audit(trace,[1],{1:[(0,0),(55*16,0)]},[1,2,3])

    def test_skip_unborrowed_obj(self):
        self.assertEqual(self.replay(mask=1<<24),(4,1,1))

    def test_upper_obj_mask(self):
        with self.assertRaisesRegex(ValueError,'OBJ'):self.replay(mask=1<<55)

    def test_wrong_scroll_source_even_when_cleared(self):
        with self.assertRaisesRegex(ValueError,'source'):self.replay(source=0x9801)
