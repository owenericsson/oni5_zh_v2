import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import cold_boot


class ColdBootTests(unittest.TestCase):
    def test_wrong_or_blank_display_rejected(self):
        config = json.loads((cold_boot.ROOT / 'data/cold-boot.json').read_text())
        for model, spec in config['models'].items():
            pixels = bytes(spec['width'] * spec['height'] * 4)
            with self.assertRaises(ValueError):
                cold_boot.checked(model, pixels, spec['rgbx_sha256'])
            with self.assertRaises(ValueError):
                cold_boot.png(pixels + b'log', spec['width'], spec['height'])

    def test_wrong_rom_stops_before_core_access(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cold_boot, 'ROOT', Path(tmp).resolve()):
            root = cold_boot.ROOT
            (root / 'data').mkdir()
            path = 'roms/original/oni5_original.gb'
            (root / path).parent.mkdir(parents=True)
            (root / path).write_bytes(b'wrong')
            (root / 'data/original.json').write_text(json.dumps({'path': path, 'sha256': '0'*64}))
            (root / 'data/cold-boot.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'original: expected'):
                cold_boot.check_titles()
            self.assertFalse((root / 'local').exists())

    def test_untrusted_archives_or_firmware_rejected(self):
        for name in ('core', 'release', 'sgb', 'dmg'):
            with self.assertRaisesRegex(ValueError, name):
                cold_boot.checked(name, b'changed', hashlib.sha256(b'original').hexdigest())
