from copy import deepcopy
from dataclasses import replace
import json
import unittest

from scripts import dialogue_program as dp


class Relocation(unittest.TestCase):
    def setUp(self):
        self.r = dp.Record('sample', 10, 13, (dp.HERO, ('macro', 1), ('control','line'),
                           ('glyph','甲'), dp.END), ())
        self.data = dp.relocate([self.r], {'sample':bytes.fromhex('57 80 81 7d 01 7f')})

    def read(self, data, macro=b'\x01\x02'):
        entries = dp.read_directory(data, [self.r])
        return dp.execute(self.r, data, entries, {1:'甲',2:'乙'}, b'\x01\x01', {1:macro})

    def test_expansion_resume(self):
        self.assertEqual(self.read(self.data), ([('line','甲乙'),('end','甲')],13))

    def test_damaged_directory_and_payload(self):
        for pos in (0,4,8,12,16,17,18,19,20,21):
            damaged = bytearray(self.data)
            damaged[pos] ^= 1
            with self.subTest(pos=pos), self.assertRaisesRegex(ValueError,'sample'):
                self.read(damaged)
        for corrupted in (self.data[:-1], self.data+b'x', self.data[:7]):
            with self.assertRaisesRegex(ValueError,'sample'):
                self.read(corrupted)
        with self.assertRaisesRegex(ValueError,'sample'):
            self.read(self.data, b'\x02\x01')

    def test_overlap(self):
        with self.assertRaisesRegex(ValueError,'sample'):
            dp.relocate([self.r,self.r], {'sample':b'12345'})

    def test_changed_branch(self):
        r = replace(self.r, end=dp.BASE+10, edges=(('carry',15),('no-carry',13)))
        rom = bytes(r.end)+bytes.fromhex('56 04 00')
        self.assertEqual(dp.resume_edges(r,rom,r.end),r.edges)
        for corrupted in [rom[:-1]+b'\x01',rom[:-1],rom[:-3]+b'\x00']:
            with self.assertRaisesRegex(ValueError,'sample'):
                dp.resume_edges(r,corrupted,r.end)

    def test_no_implicit_page(self):
        r = replace(self.r, tokens=(('control','line'),)*2+(dp.END,))
        with self.assertRaisesRegex(ValueError,'sample'):
            dp.layout(r,'甲',{})


@unittest.skipUnless((dp.ROOT/'local/m04/fusion12.zip').is_file() and
                     (dp.ROOT/json.loads((dp.ROOT/'data/original.json').read_bytes())['path']).is_file(),
                     'requires private font archive and registered original')
class OriginalCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, *cls.args = dp.inputs()

    def test_two_returns_and_wait(self):
        report, image = dp.compile_program(self.config, *self.args)
        a,b = report['records']
        self.assertEqual(a['controls'], ['clear-reset','line','wait-reset','clear-reset','end'])
        self.assertEqual(a['widths'], [[0,12,10,0,11],[0,12,9,0,11]])
        self.assertEqual((a['resume'],a['edges']), (0x332bf,(('carry',0x32e1),('no-carry',0x32c2))))
        self.assertEqual((b['resume'],b['opcode']), (0x34e92,0))
        for row in [a,b]:
            self.assertGreater(row['compiled'],row['original'])
        alt = deepcopy(self.config)
        alt['records'].reverse()
        self.assertEqual(dp.compile_program(alt,*self.args)[1],image)

    def test_refuse_by_id(self):
        for kind, message in [('name','width'),('macro','width'),('unknown','unsupported macro'),
                              ('missing','U\\+10FFFF'),('control','changed control'),('slot','unsupported macro')]:
            cfg = deepcopy(self.config)
            tokens = cfg['records'][0]['tokens']
            if kind == 'name':
                cfg['heroes'].append('一二三四五六')
            elif kind == 'macro':
                cfg['macros']['41'] += '甲'
            elif kind == 'unknown':
                tokens[1] = {'macro':99}
            elif kind == 'slot':
                del cfg['macros']['41']
            elif kind == 'missing':
                cfg['macros']['41'] = '甲\U0010ffff'
            else:
                tokens[7] = {'control':'clear-reset'}
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError,'probe.branch.*'+message):
                dp.compile_program(cfg,*self.args)
