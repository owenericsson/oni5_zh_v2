import tempfile
import unittest
from pathlib import Path

from scripts.faults import differences, rejection, snapshot
from scripts.replay import require_hit
from scripts.timing import Frames, HEADER, STATE, check_segment, segment_digest


class FaultControls(unittest.TestCase):
    def test_wrong_error_is_not_success(self):
        with self.assertRaisesRegex(ValueError, 'wrong'):
            rejection(lambda: int('wrong'), 'timeout')
        with self.assertRaisesRegex(ValueError, 'missing'):
            rejection(lambda: require_hit('dmg', {'status': 'hit'}), 'timeout')

    def test_intermediate_pixel_and_state(self):
        size = HEADER + 16
        data = bytearray(size*3) + (8192).to_bytes(4, 'little') + bytes(8192)
        original = Frames(bytes(data), size)
        data[size+HEADER+12] = 1
        data[size+STATE+58] = 20
        candidate = Frames(data, size)
        self.assertEqual(differences(original, candidate, 1, 3, 2), [
            dict(frame=2, pixels=1, box=[1, 1, 1, 1]), dict(frame=2, state=[[58, 0, 20]])])
        with self.assertRaisesRegex(ValueError, 'digest differs'):
            check_segment('dmg', 'new', '1-3', segment_digest(candidate, 1, 3),
                          segment_digest(original, 1, 3))

    def test_snapshot_detects_change_and_removal(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder)
            source = cache/'route-fixture/dmg-1/slot.sav'
            source.parent.mkdir(parents=True)
            self.assertEqual(snapshot(cache), {})
            source.write_bytes(b'one')
            before = snapshot(cache)
            source.write_bytes(b'two')
            self.assertNotEqual(snapshot(cache), before)
            self.assertNotEqual({}, before)
