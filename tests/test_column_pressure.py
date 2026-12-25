import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.column_pressure import SAMPLE,annotated


class Ownership(unittest.TestCase):
    def replay(self,src=64):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            a=bytearray(2048)
            a[64]=a[96]=130
            def snap(pc):return SAMPLE.pack(0,pc,0,0,0,0,0,a,b'',b'')
            before=snap(0x1774)
            a[0]=130
            a[64]=205
            (p/'slot-samples.bin').write_bytes(before+snap(0x1751))
            rows=[(0,0x19fe,64,130,1),(0,0x19fe,96,130,1),(1,0x1851,src,130,0),
                  (1,0x19fe,0,130,0),(1,0x19fe,64,205,0)]
            (p/'map-log.bin').write_bytes(b''.join(struct.pack('<5I',*r) for r in rows))
            return list(annotated(p))[-1][-1]

    def test_move_and_clear(self):
        self.assertEqual(self.replay(),{0,96})

    def test_wrong_source_same_tile(self):
        with self.assertRaisesRegex(ValueError,'scroll mismatch'):self.replay(96)
