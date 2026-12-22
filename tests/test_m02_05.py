import json
import unittest

from scripts.timing import ROOT, align, digest, edge, first_marker, inputs, segments


class Timing(unittest.TestCase):
    def test_frozen_events(self):
        rules = json.loads((ROOT/'data/timing.json').read_text())
        case = json.loads((ROOT/'tests/route.json').read_text())
        refs = json.loads((ROOT/'tests/timing.json').read_text())
        events = rules['events']
        scenes = {row[0] for row in events}
        self.assertEqual(len(scenes), 12)
        for scene in scenes:
            self.assertTrue({'open', 'close'} <= {e[1] for e in events if e[0] == scene})
        for model, idx in [('dmg', 3), ('sgb', 5)]:
            self.assertEqual(list(refs[model]['markers']), ['.'.join(e[:2]) for e in events])
            for phase in ('new', 'restart'):
                stream, _ = inputs(case[phase], case['wait_before'].get(model, {}))
                for e in events:
                    if e[1].startswith('load-') == (phase == 'restart'):
                        edge(stream, e[idx], e[2])
                        self.assertLessEqual(e[idx], e[idx+1])
                        self.assertLess(e[idx+1], len(stream)//2)

    def test_first_not_stable(self):
        frames = Fake([0, 0, 1, 0, 1, 1])
        self.assertEqual(first_marker(frames, 2, 6, digest(b'\x01')), 3)
        self.assertEqual(list(dict(segments(frames, [], 'dmg', 'new'))), ['1-6'])

    def test_anchor_not_delay_argument(self):
        config = {'insert_after': 1, 'max_offset': 16}
        result = align(Fake([0, 1, 2, 3]), Fake([0, 0, 0, 1, 2, 3]), config)
        self.assertEqual(result, dict(anchor=3, offset=2, raw=3, differences={}))


class Fake:
    def __init__(self, values):
        self.values = values
        self.count = len(values)

    def pixels(self, i):
        return bytes([self.values[i-1]])

    def state(self, i):
        state = bytearray(133)
        if self.values[i-1] >= 2:
            state[6], state[19] = 1, 2
            state[58:66] = bytes.fromhex('0100010000050508')
        return state
