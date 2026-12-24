import unittest

from scripts.choice_route import RULES, route, validate


class ChoiceRoute(unittest.TestCase):
    def test_only_down_differs(self):
        for model, offset in [('dmg', 0), ('sgb', 3)]:
            yes, y = route(model, 'yes')
            no, n = route(model, 'no')
            start = 31240 + offset
            self.assertEqual(y['price'], start)
            self.assertEqual(n['price'], start)
            self.assertEqual(len(yes), len(no))
            self.assertEqual([i for i, (a,b) in enumerate(zip(yes[::2],no[::2])) if a!=b],
                             list(range(start,start+6)))
            self.assertEqual(no[2*start], 8)
            for stream, frames in [(yes,y), (no,n)]:
                self.assertEqual(stream[2*(start+120)], 16)
                self.assertEqual(frames['leave'], 32920+offset)
                self.assertLess(frames['exit'], frames['join'])
                self.assertLess(frames['farewell'], frames['next'])
                self.assertLess(frames['next'], frames['inn_exit'])
                self.assertEqual(list(frames.values()), [i for i,f in enumerate(stream[1::2],1) if f])

    def test_unknown(self):
        for model, branch in [('dmg','cancel'), ('gbc','yes')]:
            with self.assertRaises(ValueError):
                route(model, branch)

    def test_candidate(self):
        expected = RULES['expected']
        row = dict(frame=123, state='ok', oam='ok', vram='ok', maps='ok', pixels='ok',
                   items=expected['buy']['items'], **expected['price'])
        ref = {'price':row, 'leave':dict(row, context=expected['rest']['context'])}
        changed = {**ref, 'price':dict(row, pixels='translated')}
        validate('dmg','no',changed,ref)
        for field in ('vram','maps','pixels','state','context','items','oam','money'):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,field):
                validate('dmg','no',dict(changed, leave={**ref['leave'],field:'broken'}),ref)
        with self.assertRaisesRegex(ValueError,'money'):
            validate('dmg','yes',changed,ref)
        with self.assertRaisesRegex(ValueError,'incomplete'):
            validate('dmg','no',{'price':row},ref)
