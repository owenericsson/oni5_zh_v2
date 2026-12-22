"""Guarded ROM builder. The source is never modified."""

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from .rom_checksums import update_checksums, verify_rom

ROOT = Path(__file__).resolve().parents[1]

def _hex_bytes(value: Any, field: str) -> bytes:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty hexadecimal string")
    try:
        result = bytes.fromhex(value)
    except ValueError as exc:
        raise ValueError(f"{field} is not valid hexadecimal") from exc
    if not result:
        raise ValueError(f"{field} must contain at least one byte")
    return result

def _hex_int(value: Any, field: str) -> int:
    if not isinstance(value, str) or not value.lower().startswith("0x"):
        raise ValueError(f"{field} must be hexadecimal, for example 0x150")
    try:
        result = int(value[2:], 16)
    except ValueError as exc:
        raise ValueError(f"{field} is not valid hexadecimal") from exc
    if result < 0:
        raise ValueError(f"{field} must not be negative")
    return result

def apply_patch_manifest(rom: bytes, manifest: Any) -> bytes:
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ValueError("patch manifest schema_version must be 1")
    expected_hash = manifest.get("source_rom_sha256")
    if not isinstance(expected_hash, str) or len(expected_hash) != 64:
        raise ValueError("source_rom_sha256 must be a 64-character SHA-256 digest")
    actual_hash = hashlib.sha256(rom).hexdigest()
    if actual_hash != expected_hash.lower():
        raise ValueError(f"source ROM SHA-256 mismatch: expected {expected_hash}, found {actual_hash}")
    target_size = _hex_int(manifest.get("target_size", f"0x{len(rom):X}"), "target_size")
    if target_size < len(rom):
        raise ValueError("target_size must not be smaller than the source ROM")
    fill = _hex_int(manifest.get("extension_fill_byte", "0xFF"), "extension_fill_byte")
    if fill > 0xFF:
        raise ValueError("extension_fill_byte must be a byte value")
    output = bytearray(rom)
    output.extend(bytes([fill]) * (target_size - len(output)))
    entries = manifest.get("patches")
    if not isinstance(entries, list) or not entries:
        raise ValueError("patches must be a non-empty list")
    patches = []
    seen: set[str] = set()
    for index, item in enumerate(entries):
        field = f"patches[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{field} must be an object")
        patch_id = item.get("id")
        if not isinstance(patch_id, str) or not patch_id or patch_id in seen:
            raise ValueError(f"{field}.id must be a unique non-empty string")
        seen.add(patch_id)
        offset = _hex_int(item.get("offset"), f"{field}.offset")
        expected = _hex_bytes(item.get("expected_hex"), f"{field}.expected_hex")
        replacement = _hex_bytes(item.get("replacement_hex"), f"{field}.replacement_hex")
        if len(expected) != len(replacement):
            raise ValueError(f"{patch_id}: expected_hex and replacement_hex must have equal lengths")
        if offset + len(expected) > target_size:
            raise ValueError(f"{patch_id}: patch range exceeds target ROM size")
        if output[offset:offset + len(expected)] != expected:
            raise ValueError(f"{patch_id}: source bytes do not match expected_hex")
        patches.append((offset, expected, replacement, patch_id))
    patches.sort()
    for previous, current in zip(patches, patches[1:]):
        if current[0] < previous[0] + len(previous[1]):
            raise ValueError(f"patches overlap: {previous[3]!r} and {current[3]!r}")
    for offset, expected, replacement, _ in patches:
        output[offset:offset + len(expected)] = replacement
    return bytes(output)

def _write_exclusive(path: Path, data: bytes) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("wb", prefix=f".{path.name}.", suffix=".tmp", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(data); handle.flush(); os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as exc:
            raise FileExistsError(f"output already exists: {path}") from exc
        temporary.unlink()
    finally:
        if temporary and temporary.exists():
            temporary.unlink()

def build_rom(source_path: Path, manifest_path: Path, output_path: Path) -> tuple[Path, str]:
    source = source_path.resolve(strict=True)
    output = output_path.resolve()
    if not source.is_file():
        raise ValueError(f"source ROM is not a file: {source}")
    if output == source:
        raise ValueError("output ROM path must differ from the source ROM path")
    if not output.parent.is_dir():
        raise ValueError(f"output directory does not exist: {output.parent}")
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return _finish_build(output, apply_patch_manifest(source.read_bytes(), manifest))


def _finish_build(output: Path, image: bytes) -> tuple[Path, str]:
    built = update_checksums(image)
    if not verify_rom(built).passed:
        raise ValueError("generated ROM failed size or checksum verification")
    _write_exclusive(output, built)
    if output.read_bytes() != built:
        raise OSError(f"written output does not match generated ROM: {output}")
    return output, hashlib.sha256(built).hexdigest()


def build_baseline(build_id: str) -> tuple[Path, str]:
    """Build only the registered original, with no patch or extension stage."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", build_id):
        raise ValueError("invalid build ID: use 1-64 letters, digits, '-' or '_', starting alphanumeric")
    profile = json.loads((ROOT / 'data/original.json').read_text(encoding='utf-8'))
    source = ROOT / profile['path']
    base = ROOT / 'roms/build'
    if base.resolve() != base or source.resolve(strict=True).parent != ROOT / 'roms/original':
        raise ValueError('unexpected original or build directory')
    image = source.read_bytes()
    if len(image) != profile['size_bytes'] or hashlib.sha256(image).hexdigest() != profile['sha256']:
        raise ValueError('original size or SHA-256 mismatch')
    if not verify_rom(image).passed:
        raise ValueError('original ROM checksum verification failed')
    directory = base / build_id
    directory.mkdir(parents=True, exist_ok=False)
    output, digest = _finish_build(directory / 'oni5.gb', image)
    if output.read_bytes() != image or source.read_bytes() != image:
        raise ValueError('baseline or original differs from initial input')
    return output, digest
