import json
import struct
import unittest
from dataclasses import replace

from scripts.dialogue_origin import Observation, observe, resolve, ROOT, digest


class TestOrigins(unittest.TestCase):
    def test_reads(self):
        def event(pc, hl=0, bank=36, af=0):
            return struct.pack('<9H', 25, bank, pc, 0, af, 0, 0, hl, 0)
        trace = (event(0x2030, 0x4100) + event(0x6e88) + event(0x2030, 0x4101)
                 + event(0x2030, 0x4200, 12) + event(0x2030, 0x4102)
                 + event(0x1751, af=0x7f00))
        self.assertFalse(observe(trace))
        self.assertEqual(observe(trace + event(0x2030, 0x4103)),
                         {0x10100: [Observation(25, (0x10100, 0x10101, 0x10102), 0x10103)]})

    def test_locked_sources(self):
        path = ROOT/'roms/original/oni5_original.gb'
        if not path.is_file():
            self.skipTest('requires local original')
        rom = path.read_bytes()
        lock = (ROOT/'data/ordinary-batch.json').read_bytes()
        draft = json.loads((ROOT/'data/ordinary-draft.json').read_bytes())
        self.assertEqual(digest(lock), draft['batch_sha256'])
        for case, row in zip(draft['records'], json.loads(lock)['records'], strict=True):
            start, end = row['offset'], row['next']
            # Synthetic witnesses exercise rejection; real traces are checked separately.
            obs = {m: {start: [Observation(row['contexts'][0][m], tuple(range(start, end)), end)]}
                   for m in ('dmg', 'sgb')}
            self.assertEqual(resolve(case, rom, obs)[:2], (start, end))
            if 'map' in case:
                with self.assertRaises(ValueError):
                    resolve({k:v for k,v in case.items() if k != 'event'}, rom, obs)
                continue
            hit = obs['sgb'][start][0]
            for bad in ([], [hit, hit], [replace(hit, resume=end+1)],
                        [replace(hit, reads=hit.reads[:-1])], [replace(hit, frame=0)]):
                obs['sgb'][start] = bad
                with self.assertRaisesRegex(ValueError, case['id']):
                    resolve(case, rom, obs)
