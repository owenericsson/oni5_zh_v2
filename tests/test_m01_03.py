import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.rom_checksums import update_checksums

class M0103CommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        source = bytearray(0x8000); source[0x148] = 0
        self.source = self.root / "source.gb"; self.source.write_bytes(update_checksums(source))
        self.manifest = self.root / "manifest.json"; self.output = self.root / "output.gb"
    def tearDown(self): self.tmp.cleanup()
    def make_manifest(self, source=None):
        if source is None:
            source = self.source.read_bytes()
        elif isinstance(source, Path):
            source = source.read_bytes()
        return {"schema_version": 1, "source_rom_sha256": hashlib.sha256(source).hexdigest(), "patches": [{"id": "noop", "offset": "0x200", "expected_hex": "00", "replacement_hex": "00"}]}
    def run_build(self, source=None, output=None, manifest=None):
        if manifest is None:
            manifest = self.make_manifest() if source and not Path(source).exists() else self.make_manifest(source)
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        return subprocess.run([sys.executable, "-m", "scripts.oni5", "build", str(source or self.source), str(self.manifest), str(output or self.output)], capture_output=True, text=True)
    def test_build_writes_separate_output_and_preserves_source(self):
        before = self.source.read_bytes(); result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr); self.assertEqual(self.source.read_bytes(), before); self.assertEqual(self.output.read_bytes(), before)
    def test_missing_source_is_rejected_without_output(self):
        result = self.run_build(source=self.root / "missing.gb"); self.assertNotEqual(result.returncode, 0); self.assertFalse(self.output.exists())
    def test_wrong_fingerprint_is_rejected(self):
        manifest = self.make_manifest(); manifest["source_rom_sha256"] = "0" * 64
        result = self.run_build(manifest=manifest); self.assertNotEqual(result.returncode, 0); self.assertFalse(self.output.exists())
    def test_source_as_output_is_rejected(self):
        before = self.source.read_bytes(); result = self.run_build(output=self.source)
        self.assertNotEqual(result.returncode, 0); self.assertEqual(self.source.read_bytes(), before)
    def test_existing_output_is_rejected(self):
        self.output.write_bytes(b"keep"); result = self.run_build()
        self.assertNotEqual(result.returncode, 0); self.assertEqual(self.output.read_bytes(), b"keep")

if __name__ == "__main__": unittest.main()
