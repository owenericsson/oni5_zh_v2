import hashlib
import io
import unittest
from zipfile import ZipFile

from scripts.glyph_index import compile_runs, pack


def font(chars):
    # An 11-bit-wide top row and a one-pixel offset row exercise both strides.
    parts = ['FONTBOUNDINGBOX 12 12 0 -2']
    for i, c in enumerate(chars):
        box = '11 1 0 9\nBITMAP\n8020' if i == 0 else '1 1 11 -2\nBITMAP\n80'
        parts.append(f'STARTCHAR test\nENCODING {ord(c)}\nBBX {box}\nENDCHAR')
    buf = io.BytesIO()
    with ZipFile(buf, 'w') as archive:
        archive.writestr('font.bdf', '\n'.join(parts))
    raw = buf.getvalue()
    return {'size': 12, 'member': 'font.bdf', 'notices': [],
            'sha256': hashlib.sha256(raw).hexdigest()}, raw


class GlyphIndex(unittest.TestCase):
    def test_order_reuse_and_offsets(self):
        source = font('一二')
        runs = [{'id':'b', 'text':'二一二'}, {'id':'a', 'text':'一'}]
        report, blob = compile_runs(runs, *source)
        self.assertEqual((report, blob), compile_runs(runs[::-1], *source))
        self.assertEqual(report['runs'], {'a':[0], 'b':[1,0,1]})
        self.assertEqual(blob, b'\x80\x20'+bytes(33)+b'\x01')
        self.assertEqual(pack([0xabc, 0xdef]+[0]*10), bytes.fromhex('abcdef')+bytes(15))

    def test_more_than_256_ids(self):
        chars = ''.join(chr(0x4e00+i) for i in range(300))
        report, blob = compile_runs([{'id':'long', 'text':chars}], *font(chars))
        self.assertEqual(report['runs']['long'], list(range(300)))
        self.assertEqual(len(blob), 300*18)

    def test_all_missing_occurrences_no_payload(self):
        report, blob = compile_runs([{'id':'x','text':'一二二'}, {'id':'y','text':'二'}], *font('一'))
        self.assertIsNone(blob)
        self.assertEqual(report['missing'], [{'id':key,'position':pos,'codepoint':'U+4E8C'}
                                             for key,pos in [('x',2),('x',3),('y',1)]])

    def test_invalid_source_and_id(self):
        source, raw = font('一')
        item = {'id':'same', 'text':'一'}
        with self.assertRaisesRegex(ValueError, 'duplicate ID'):
            compile_runs([item, item], source, raw)
        with self.assertRaisesRegex(ValueError, 'archive mismatch'):
            compile_runs([item], source, raw+b'x')
