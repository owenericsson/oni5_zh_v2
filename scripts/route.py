"""Natural new game -> battery -> fresh boot, with sparse frame observations."""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from .cold_boot import ROOT, check_log, checked, compile_runner, load_inputs, png


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inputs(steps, waits):
    stream = bytearray()
    frames = {}
    for name, actions in steps.items():
        stream.extend(b'\0\0' * waits.get(name, 0))
        for word in actions.split():
            while word:
                match = re.match(r'_([1-9]\d*)|([RLUDABST])(?:\*([1-9]\d*))?', word)
                if not match:
                    raise ValueError(f'{name}: invalid action {word}')
                idle, key, count = match.groups()
                if idle:
                    stream.extend(b'\0\0' * int(idle))
                else:
                    mask = 1 << 'RLUDABST'.index(key)
                    stream.extend((bytes((mask, 0)) * 6 + bytes(68)) * int(count or 1))
                word = word[match.end():]
        if not actions.strip():
            raise ValueError(f'{name}: empty step')
        stream[-1] = 1
        frames[name] = len(stream) // 2
    return stream, frames


def observe(sample, fields):
    vram, oam, io, hram, regs, ram, pixels = sample
    obs = {}
    for name, (address, length) in fields.items():
        addr = int(address, 16)
        data, base = (hram, 0xff80) if addr >= 0xff80 else (ram, 0xc000)
        raw = data[addr-base:addr-base+length]
        obs[name] = int.from_bytes(raw, 'little') if name == 'money' else raw.hex()
    # Visible BG tile IDs, not a rendering of the window or sprites.
    y, x = io[0x42:0x44]
    base = 0x1c00 if io[0x40] & 8 else 0x1800
    bg = bytes(vram[base + ((y//8+j) % 32)*32 + (x//8+i) % 32]
               for j in range(18) for i in range(20))
    obs.update(maps=digest(vram[0x1800:]), bg=digest(bg), hero=oam[:8].hex(),
               neighbor=oam[8:10].hex(), pixels=digest(pixels), sample=digest(b''.join(sample)))
    return obs


def check(name, actual, expected):
    for key, value in expected.items():
        if actual[key] != value:
            raise ValueError(f'{name}.{key}: expected {value}, got {actual[key]}')


def compare(rows):
    for left, right, keys in [
            ('near', 'talk', ('hero', 'neighbor')), ('talk', 'again', ('hero', 'neighbor', 'maps')),
            ('back', 'map1', ('maps',)), ('menu1', 'return1', ('maps',)),
            ('menu2', 'return2', ('maps',)), ('world', 'map2', ('maps',)),
            ('rest', 'done', ('maps', 'state')), ('done', 'loaded', ('bg', 'hero', 'state', 'pixels'))]:
        check(right, rows[right], {k: rows[left][k] for k in keys})


def run(runner, model, boot, rom, spec, case, rules, maps, folder):
    folder.mkdir()
    rows = {}
    battery = b''
    for phase in ('new', 'restart'):
        stream, frames = inputs(case[phase], case['wait_before'].get(model, {}))
        payload = boot + rom + struct.pack('<I', len(battery)) + battery + stream
        result = subprocess.run([runner, model, str(len(stream)//2), 'route'], input=payload,
                                cwd=folder, capture_output=True, timeout=90)
        (folder / f'{phase}.log').write_bytes(result.stderr)
        result.check_returncode()
        check_log(model, result.stderr)
        w, h = spec['width'], spec['height']
        packet = struct.Struct(f'<8192s160s128s127s12s8192s{w*h*4}s')
        out = result.stdout
        end = packet.size * len(frames)
        if len(out) != end + 4 + 8192 or struct.unpack_from('<I', out, end)[0] != 8192:
            raise ValueError(f'{phase}: malformed samples or battery')
        for i, (name, frame) in enumerate(frames.items()):
            sample = packet.unpack_from(out, i * packet.size)
            (folder / f'{name}.png').write_bytes(png(sample[-1], w, h))
            row = rows[name] = dict(frame=frame, **observe(sample, rules['fields']))
            with (folder / 'events.jsonl').open('a') as log:
                print(json.dumps({name: row}), file=log)
            target = maps[name]
            check(f'{model}/{name}@{frame}', row, dict(rules['expected'].get(name, {}),
                  maps=target[model] if isinstance(target, dict) else target))
        if phase == 'new':
            battery = out[end+4:]
            if len(set(battery)) == 1:
                raise ValueError('empty battery after save')
            (folder / 'slot.sav').write_bytes(battery)
    compare(rows)
    return rows, digest(battery)


def verify_routes():
    cfg, cache, archive, boots, rom = load_inputs()
    case = json.loads((ROOT / 'tests/route.json').read_text())
    maps = json.loads((ROOT / 'tests/route-maps.json').read_text())
    rules = json.loads((ROOT / 'data/route.json').read_text())
    if [*case['new'], *case['restart']] != list(maps) or not rules['expected'].keys() <= maps.keys():
        raise ValueError('route checkpoints missing or out of order')
    checked('route original', rom, rules['rom_sha256'])
    evidence = Path(tempfile.mkdtemp(prefix='route-', dir=cache))
    try:
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            runner = compile_runner(Path(tmp), archive, cfg['sameboy'])
            for model, boot in boots.items():
                first, second = [run(runner, model, boot, rom, cfg['models'][model], case,
                                     rules, maps, evidence / f'{model}-{n}') for n in (1, 2)]
                for name, row in first[0].items():
                    check(f'{model}/repeat/{name}', second[0][name], row)
                if first[1] != second[1]:
                    raise ValueError(f'{model}: battery differs between runs')
        checked('original after route', (ROOT / 'roms/original/oni5_original.gb').read_bytes(),
                rules['rom_sha256'])
    except (ValueError, subprocess.SubprocessError) as exc:
        raise ValueError(f'{exc}; evidence {evidence.relative_to(ROOT)}') from exc
    print(f'PASS 6/6 DMG/SGB x2, {len(maps)} checkpoints + battery reload; {evidence.relative_to(ROOT)}')
