"""Offline cold-start check. Only verified buffers cross into the emulator."""

import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import tarfile
import tempfile
import zipfile
import zlib

from .build_rom import ROOT


def checked(label, data, expected):
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise ValueError(f'{label}: expected {expected}, got {digest}')
    return data


def compile_runner(work, archive, version, *, trace=False, events=False, tiles=False, prototype=False, bench=False):
    core = f'SameBoy-{version}/Core/'
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as tar:
        tar.extractall(work, members=[m for m in tar if m.name.startswith(core) and m.isfile()],
                       filter='data')
    source = work / f'SameBoy-{version}'
    if tiles:
        from .tile_hooks import instrument
        instrument(source / 'Core')
    if trace:
        memory = source / 'Core/memory.c'
        code = memory.read_text()
        store = 'gb->vram[(addr & 0x1FFF) + (gb->cgb_vram_bank? 0x2000 : 0)] = value;'
        if code.count(store) != 1:
            raise ValueError('SameBoy VRAM store changed')
        memory.write_text(code.replace(store, store + '''
    extern void trace_store(GB_gameboy_t *, uint16_t, uint8_t);
    trace_store(gb, addr, value);'''))
    runner = work / 'cold-boot'
    subprocess.run(['clang', '-std=gnu11', '-O2', '-DGB_INTERNAL', f'-DGB_VERSION="{version}"',
                    *(['-DONI_TRACE'] if trace else []), *(['-DONI_EVENTS'] if events else []),
                    *(['-DONI_TILES'] if tiles else []), *(['-DONI_PROTOTYPE'] if prototype else []),
                    '-I', source, ROOT / ('scripts/tile_bench.c' if bench else 'scripts/cold_boot.c'),
                    *sorted((source / 'Core').glob('*.c')),
                    '-o', runner], cwd=work, check=True, timeout=120)
    return runner


def png(rgbx, width, height):
    # Hash the raw display buffer, not a compressor-dependent PNG stream.
    def chunk(tag, payload):
        return (struct.pack('>I', len(payload)) + tag + payload +
                struct.pack('>I', zlib.crc32(tag + payload)))

    if len(rgbx) != width * height * 4:
        raise ValueError('unexpected frame size')
    rgb = bytearray(rgbx)
    del rgb[3::4]
    stride = width * 3
    lines = b''.join(b'\0' + rgb[i:i+stride] for i in range(0, len(rgb), stride))
    header = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) +
            chunk(b'IDAT', zlib.compress(lines)) + chunk(b'IEND', b''))


def load_inputs():
    cfg = json.loads((ROOT / 'data/cold-boot.json').read_text())
    original = json.loads((ROOT / 'data/original.json').read_text())
    source = ROOT / original['path']
    cache = ROOT / 'local/m02'
    if cache.resolve() != cache or source.resolve() != ROOT / 'roms/original/oni5_original.gb':
        raise ValueError('unexpected private path')
    rom = checked('original', source.read_bytes(), original['sha256'])
    checked('title baseline ROM', rom, cfg['rom_sha256'])
    archive = checked('core', (cache / 'source.tgz').read_bytes(), cfg['source_sha256'])
    release = checked('release', (cache / 'release.zip').read_bytes(), cfg['release_sha256'])
    with zipfile.ZipFile(io.BytesIO(release)) as package:
        boots = {m: checked(m, package.read(m + '_boot.bin'), cfg['models'][m]['boot_sha256'])
                 for m in ('dmg', 'sgb')}

    return cfg, cache, archive, boots, rom


def check_log(model, diagnostics):
    warnings = diagnostics.decode(errors='replace').strip()
    if warnings and not (model == 'sgb' and warnings ==
            'Unimplemented SGB command 19: c9 01' + ' 00' * 14):
        raise ValueError(f'{model}: unexpected core diagnostics')


def check_titles():
    cfg, cache, archive, boots, rom = load_inputs()
    evidence = Path(tempfile.mkdtemp(prefix='title-', dir=cache))
    frame = str(cfg['frame'])
    try:
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            runner = compile_runner(Path(tmp), archive, cfg['sameboy'])
            for model, boot in boots.items():
                spec = cfg['models'][model]
                for run in (1, 2):
                    case = f'{model}-{run}'
                    with tempfile.TemporaryDirectory(dir=tmp) as isolated:
                        result = subprocess.run([runner, model, frame, frame], input=boot + rom,
                                                cwd=isolated, capture_output=True, timeout=30)
                    (evidence / f'{case}.log').write_bytes(result.stderr)
                    result.check_returncode()
                    image = png(result.stdout, spec['width'], spec['height'])
                    (evidence / f'{case}.png').write_bytes(image)
                    checked(f'{case} frame {frame}', result.stdout, spec['rgbx_sha256'])
                    check_log(model, result.stderr)
        checked('original after run', (ROOT / 'roms/original/oni5_original.gb').read_bytes(), cfg['rom_sha256'])
    except subprocess.SubprocessError as exc:
        raise ValueError(f'cold-boot: {exc}; evidence {evidence.relative_to(ROOT)}') from exc
    except ValueError as exc:
        raise ValueError(f'{exc}; evidence {evidence.relative_to(ROOT)}') from exc
    print(f'PASS 4/4 DMG/SGB title frame {frame}; known SGB limit: 0x19; {evidence.relative_to(ROOT)}')
