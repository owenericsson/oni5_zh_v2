import json
import unittest
from collections import Counter

from scripts.coverage import DEST, OUT, ROOT, build, snapshot


class Coverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads((DEST/'summary.json').read_bytes())
        cls.items = list(map(json.loads, (DEST/'contexts.jsonl').read_bytes().splitlines()))
        _, *rows = map(json.loads, OUT.read_bytes().splitlines())
        cls.rows = {x['id']:x for x in rows}

    def test_rebuild(self):
        for name, content in snapshot().items():
            self.assertEqual(content, (DEST/name).read_bytes())
        self.assertEqual(len(self.items),len({x['id'] for x in self.items}))
        self.assertEqual(self.meta['N'],66)
        self.assertEqual(sum(x['N'] for x in self.meta['batches']),66)
        self.assertEqual(sum(x['unknown'] for x in self.meta['batches']),len(self.items)-66)
        self.assertEqual(self.meta['exceptions'],[])
        self.assertIsNone(self.meta['fallbacks'])

    def test_shared(self):
        for record, branches in [('EV-57-0EE7',{'talk','again'}),
                                 ('LIST-01-7149',{'price-7033','stock-722E'})]:
            required = [x for x in self.items if x['record']==record and x['status']=='required']
            self.assertEqual(len(required),2)
            self.assertEqual({x['branch'] for x in required},branches)
            for x in required:
                self.assertEqual([k[:3] for k in x['refs']],['dmg','sgb'])
        shared = [x for x in self.items if x['record']=='EV-57-3CD5']
        self.assertEqual({x['branch'] for x in shared},{'M07-E1C','M37-E08'})
        self.assertTrue(all(x['status']=='unknown' for x in shared))

    def test_evidence(self):
        refs = Counter(k for x in self.items for k in x['refs'])
        self.assertEqual(len([k for k in refs if k.startswith(('dmg-','sgb-'))]),502)
        for k,r in self.rows.items():
            if r['kind']=='observed':
                self.assertTrue(any(x['record']==k for x in self.items))
            else:
                self.assertEqual(refs[k],len(r.get('roots',[k])))
        self.assertEqual(len([x for x in self.items if x['id'].startswith('Q-WIN-')]),11)

    def test_unpaired_or_wrong_model(self):
        entries = json.loads((ROOT/'data/windows.json').read_bytes())['entries']
        key = 'sgb-new-E000'
        with self.assertRaisesRegex(ValueError,'model mismatch'):
            build({**self.rows,key:dict(self.rows[key],offset=123)},entries,[])
        with self.assertRaisesRegex(ValueError,'unaccounted'):
            build({**self.rows,'sgb-new-E999':self.rows[key]},entries,[])
