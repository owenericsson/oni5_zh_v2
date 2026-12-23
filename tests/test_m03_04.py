from copy import deepcopy
import unittest

from scripts.windows import INVENTORY, route, validate, verify_select


class Windows(unittest.TestCase):
    def test_scope(self):
        validate(INVENTORY)
        entries = INVENTORY['entries']
        samples = [s for item in entries.values() for s in item['samples']]
        self.assertEqual(len(samples), 32)
        self.assertEqual(sum(s[1].startswith('WRAM:') for s in samples), 8)
        for model in ('dmg', 'sgb'):
            stream, frames = route(model)
            self.assertEqual(len(frames), 40)
            self.assertEqual(len(stream), 2*frames['select'])
            self.assertEqual(frames['select']-frames['done'], 280)
            self.assertTrue(all(stage in frames for stage, _, _ in samples))

    def test_missing_category_gap_and_duplicate(self):
        for kind in ('missing', 'gap', 'duplicate'):
            inv = deepcopy(INVENTORY)
            entries = inv['entries']
            if kind == 'missing':
                del entries['ending']
            elif kind == 'gap':
                entries['spell']['gap'] = ''
            else:
                entries['inn']['samples'] *= 2
            with self.assertRaises(ValueError):
                validate(inv)

    def test_shared_sources_not_merged(self):
        entries = INVENTORY['entries']
        self.assertIn(['stock','01:7149','722E'], entries['shop']['samples'])
        self.assertIn(['price','01:7149','7033'], entries['inn']['samples'])

    def test_select_requires_reads_and_dispatch(self):
        rom = bytearray(0x40000)
        rom[0x21f1b] = 0x57
        rom[0x21f3d] = 0x7f
        events, rows = [], []
        for addr in range(0x5f1b, 0x5f3e):
            value = rom[0x1c000+addr]
            events.extend([(1,8,0x2030,0x46,0,0,0,addr,0),
                           (1,8,0x2031,0,0,value << 8,0,addr,0)])
            if addr != 0x5f1b:
                rows.append((1,8,0x1751,0,value << 8,0,0))
        verify_select(rom, events, rows)
        for ev, dispatch in [(events[2:], rows), (events, rows[:-1])]:
            with self.assertRaisesRegex(ValueError, 'Select source'):
                verify_select(rom, ev, dispatch)
