import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from scripts.replay import ROOT, compare, digest, masks, observe, plan_for, restore


class ReplayTests(unittest.TestCase):
    def test_inclusive_masks_and_release(self):
        case = {'limit': 4, 'keys': [[1, 2, 'UP'], [2, 3, 'A']]}
        self.assertEqual(masks(case), bytes([4, 20, 16, 0]))
        for invalid in ([0, 1, 'A'], [2, 5, 'B'], [1, 2, 'DOWN'], [2, 2, 'X']):
            with self.assertRaises(ValueError):
                masks({'limit': 4, 'keys': case['keys'] + [invalid]})

    def test_timeout_preserves_input_prefix(self):
        case = json.loads((ROOT / 'tests/title-replay.json').read_text())
        cfg = json.loads((ROOT / 'data/cold-boot.json').read_text())
        full = plan_for(case, 'sgb', cfg, False)
        short = plan_for(case, 'sgb', cfg, True)
        self.assertEqual(short['masks'], full['masks'][:1286*2])
        self.assertEqual(short['targets'], full['targets'])

    def simulate(self, frames):
        packet = b''.join(bytes(8204) + frame for frame in frames)
        proc = SimpleNamespace(stdin=io.BytesIO(), stdout=io.BytesIO(packet))
        plan = {'environment': {'frame': 1200}, 'masks': '080000',
                'targets': [['one', digest(b'1111')], ['two', digest(b'2222')]]}
        with tempfile.TemporaryDirectory() as tmp:
            result = observe(proc, plan, {'width': 1, 'height': 1}, Path(tmp))
            self.assertTrue((Path(tmp) / 'stop.png').is_file())
            return result

    def test_ordered_hits_including_last_frame(self):
        result = self.simulate([b'2222', b'1111', b'2222'])
        self.assertEqual(result['status'], 'hit')
        self.assertEqual([x['frame'] for x in result['events']], [2, 3])

    def test_unreached_event_and_state_drift(self):
        result = self.simulate([b'1111', b'1111', b'1111'])
        self.assertEqual((result['status'], result['pending']), ('timeout', 'two'))
        for key in ('wram', 'registers', 'rgbx', 'frame'):
            changed = {**result, 'stop': {**result['stop'], key: None}}
            with self.assertRaisesRegex(ValueError, key):
                compare(result, changed)

    def test_broken_core_is_not_a_timeout(self):
        with self.assertRaisesRegex(ValueError, 'truncated'):
            self.simulate([b'1111'])

    def test_restore_refuses_environment_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            (folder / 'input.json').write_text('{"environment": {}}')
            (folder / 'result.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'baseline changed'):
                restore(folder, folder, {'sameboy': 'different'}, self.fail)
