import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.build_rom import build_baseline
from scripts.rom_checksums import update_checksums


class BaselineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        override = patch('scripts.build_rom.ROOT', root)
        override.start()
        self.addCleanup(override.stop)
        self.base = root / 'roms/build'
        self.source = root / 'roms/original/input.gb'
        self.source.parent.mkdir(parents=True)
        self.image = update_checksums(bytes(0x8000))
        self.source.write_bytes(self.image)
        (root / 'data').mkdir()
        (root / 'data/original.json').write_text(json.dumps({
            'path': 'roms/original/input.gb', 'size_bytes': len(self.image),
            'sha256': hashlib.sha256(self.image).hexdigest(),
        }))

    def test_two_independent_builds(self):
        for name in ('a', 'b'):
            output, digest = build_baseline(name)
            self.assertEqual(output, self.base / name / 'oni5.gb')
            self.assertEqual(output.read_bytes(), self.image)
            self.assertEqual(digest, hashlib.sha256(self.image).hexdigest())
            self.assertEqual(self.source.read_bytes(), self.image)
        self.assertRaises(FileExistsError, build_baseline, 'a')

    def test_existing_empty_directory(self):
        directory = self.base / 'taken'
        directory.mkdir(parents=True)
        self.assertRaises(FileExistsError, build_baseline, 'taken')
        self.assertEqual(list(directory.iterdir()), [])

    def test_wrong_fingerprint(self):
        self.source.write_bytes(bytes(len(self.image)))
        self.assertRaisesRegex(ValueError, 'SHA-256', build_baseline, 'bad')
        self.assertFalse(self.base.exists())

    def test_path_escape(self):
        for name in ('', '..', '../original', '/absolute', 'a/b'):
            self.assertRaises(ValueError, build_baseline, name)
        self.base.symlink_to(self.source.parent, target_is_directory=True)
        self.assertRaises(ValueError, build_baseline, 'escape')
        self.assertEqual(list(self.source.parent.iterdir()), [self.source])
