import json
import unittest

from scripts.route import ROOT, check, compare, inputs


class RouteTests(unittest.TestCase):
    def test_cold_inputs(self):
        case = json.loads((ROOT / 'tests/route.json').read_text())
        for model, extra in [('dmg', 0), ('sgb', 3)]:
            data, frames = inputs(case['new'], case['wait_before'].get(model, {}))
            self.assertEqual(frames['fight'], 12700)
            self.assertEqual(frames['done'], 33610 + extra)
            self.assertEqual(data[:2400:2], bytes(1200))
            self.assertEqual([i for i, v in enumerate(data[1::2], 1) if v], list(frames.values()))
        self.assertEqual(inputs(case['restart'], {})[1]['loaded'], 2000)

    def test_invalid_key(self):
        with self.assertRaises(ValueError):
            inputs({'fight': 'A*20?'}, {})

    def test_money_alone_cannot_pass_sale(self):
        expected = json.loads((ROOT / 'data/route.json').read_text())['expected']
        with self.assertRaisesRegex(ValueError, 'sell1.items'):
            check('sell1', dict(expected['stock'], money=21), expected['sell1'])

    def test_reload_requires_state_and_screen(self):
        case = json.loads((ROOT / 'tests/route.json').read_text())
        for key in ('bg', 'hero', 'state', 'pixels'):
            rows = {k: dict.fromkeys('hero neighbor maps bg state pixels'.split(), 'same')
                    for k in [*case['new'], *case['restart']]}
            rows['loaded'][key] = 'changed'
            with self.assertRaisesRegex(ValueError, f'loaded.{key}'):
                compare(rows)
