from collections import Counter
from copy import deepcopy
import json
import unittest

from scripts.dialogue_lines import compile_dialogue
from scripts.dialogue_origin import ROOT, Observation


class TestClauses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT/'roms/original/oni5_original.gb'
        if not path.is_file():
            raise unittest.SkipTest('requires original')
        cls.rom = path.read_bytes()
        cls.rows = json.loads((ROOT/'data/ordinary-lines.json').read_bytes())
        lock = json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['records']
        cls.obs = {m: {r['offset']: [Observation(r['contexts'][0][m],
                      tuple(range(r['offset'], r['next'])), r['next'])] for r in lock}
                   for m in ('dmg', 'sgb')}

    def test_groups(self):
        def run(hero):
            return [compile_dialogue(r, self.rom, self.obs, hero) for r in self.rows]
        group = run('琥金丸')
        self.assertEqual(len(group), 31)
        self.assertEqual(Counter(len(p) for r in group for p in r.pages()), {2:25, 3:13, 4:4})
        self.assertEqual(list(group[0].pages())[1], ('学生', '明白！！'))
        self.assertEqual(sum(len(c.references) for r in group for c in r.clauses), 111)
        for a,b in zip(group, run('甲'), strict=True):
            self.assertEqual([(c.text.replace('琥金丸','甲'),c.action,c.cursor) for c in a.clauses],
                             [(c.text,c.action,c.cursor) for c in b.clauses])

    def test_reject(self):
        for index, field, value in [(4,0,'学生'), (0,1,[{'macro':46}]), (0,2,'end'),
                                    (1,0,'超'*13), (0,0,'{hero}'), (0,0,'静\n奈')]:
            case = deepcopy(self.rows[0])
            case['segments'][index][field] = value
            with self.assertRaisesRegex(ValueError, case['id']):
                compile_dialogue(case, self.rom, self.obs, '琥金丸')
        case = deepcopy(next(r for r in self.rows if '{hero}' in str(r)))
        line = next(c for c in case['segments'] if '{hero}' in c[0])
        line[0] = line[0].replace('{hero}', '琥金丸')
        with self.assertRaisesRegex(ValueError, case['id']):
            compile_dialogue(case, self.rom, self.obs, '琥金丸')
