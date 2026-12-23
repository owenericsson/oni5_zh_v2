"""Observe non-story text consumers without changing game state."""
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from .cold_boot import ROOT, check_log, compile_runner, load_inputs
from .route import check, digest, inputs, observe
from .events import reads
from .rom_address import to_offset
from .event_codec import decode, encode, TABLE

INVENTORY = json.loads((ROOT/'data/windows.json').read_text())
CATEGORIES = set('start select status system shop inn item spell battle title ending'.split())


def validate(inv):
    if set(inv['entries']) != CATEGORIES:
        raise ValueError('incomplete window categories')
    for name, item in inv['entries'].items():
        if not item['gap'].strip() or not item['owner'].startswith('M'):
            raise ValueError(f'Q-WIN-{name}: missing follow-up')
        if len(set(map(tuple, item['samples']))) != len(item['samples']):
            raise ValueError(f'{name}: duplicate trigger')
    title = json.loads((ROOT/inv['title']).read_text())
    if title['rom_sha256'] != inv['rom']:
        raise ValueError('title trace ROM mismatch')


def verify_select(rom, events, rows):
    (bank, start), (last_bank, end) = [tuple(int(x, 16) for x in address.split(':'))
                                    for address in INVENTORY['select_span']]
    pos = to_offset(bank, start)
    raw = rom[pos:to_offset(last_bank, end)+1]
    if bank != last_bank or raw[0] != 0x57:
        raise ValueError('invalid Select extent')
    tokens = decode(raw[1:], 0x57, pos+1, 'WIN-select')
    if encode(tokens, 0x57) != raw[1:]:
        raise ValueError('Select roundtrip mismatch')
    expected = [(bank, start, raw[0])]
    dispatched = []
    for i, (kind, value) in enumerate(tokens, 1):
        expected.append((bank, start+i, raw[i]))
        dispatched.append(raw[i])
        if kind == 'macro':
            slot = TABLE['base']+2*value
            target = struct.unpack_from('<H', rom, 0x30000+slot)[0]
            count = rom[0x30000+target]
            for p in [slot, slot+1, *range(target, target+count+1)]:
                expected.append((12, 0x4000+p, rom[0x30000+p]))
            dispatched.extend(rom[0x30001+target:0x30001+target+count])
    observed = reads(events, rom)
    if observed[-len(expected):] != expected or dispatched != [r[4] >> 8 for r in rows if r[2] == 0x1751]:
        raise ValueError('Select source or dispatch mismatch')


def verify(folder, model, rom):
    validate(INVENTORY)
    if digest(rom) != INVENTORY['rom']:
        raise ValueError('window trace ROM mismatch')
    frames = route(model)[1]
    blob = (folder/'windows.bin').read_bytes()
    rows = list(struct.iter_unpack('<7H', blob))
    events = [r for r in struct.iter_unpack('<9H', (folder/'events.bin').read_bytes()) if r[0] > frames['done']]
    verify_select(rom, events, [r for r in rows if r[0] > frames['done']])
    found = set()
    stages = iter(frames.items())
    stage, limit = next(stages)
    for i, (frame, bank, pc, hl, _, _, ret) in enumerate(rows):
        if pc != 0x1934:
            continue
        while frame > limit:
            stage, limit = next(stages)
        after = rows[i+1]
        if after[2] != 0x1935 or after[3] != hl+1 or after[1] != bank or after[6] != ret:
            raise ValueError(f'{stage}: invalid cursor at {hl:04X}')
        if hl < 0x8000:
            logical = bank & 31 if hl >= 0x4000 else 0
            if rom[to_offset(logical, hl)] != after[4] >> 8:
                raise ValueError(f'{stage}: source mismatch at {hl:04X}')
            source = f'{logical:02X}:{hl:04X}'
        elif 0xc000 <= hl < 0xe000:
            source = f'WRAM:{hl:04X}'
        else:
            raise ValueError(f'{stage}: unknown source {hl:04X}')
        found.add((stage, source, f'{ret:04X}'))
    count = 0
    for name, item in INVENTORY['entries'].items():
        for sample in item['samples']:
            if tuple(sample) not in found:
                raise ValueError(f'{model}/{name}: missing {sample}')
            count += 1
    if digest(blob) != INVENTORY['trace'][model]:
        raise ValueError(f'{model}: window trace changed')
    print(f'PASS {model}: {count} samples + Select, {len(found)} distinct cursor tuples')


def route(model):
    case = json.loads((ROOT/'tests/route.json').read_text())
    return inputs(dict(case['new'], select='S_240'), case['wait_before'].get(model, {}))


def capture(crosscheck=False):
    cfg, _, archive, boots, rom = load_inputs()
    rules = json.loads((ROOT/'data/route.json').read_text())
    maps = json.loads((ROOT/'tests/route-maps.json').read_text())
    base = ROOT/'local/m03'
    if base.resolve() != base:
        raise ValueError('unexpected private path')
    base.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='windows-', dir=base))
    print(folder.relative_to(ROOT), flush=True)
    env = dict(os.environ, ONI_WINDOW_TRACE='1')
    if crosscheck:
        env['ONI_CROSSCHECK'] = '1'
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        runner = compile_runner(Path(tmp), archive, cfg['sameboy'], events=True)
        for model, boot in boots.items():
            path = folder/model
            path.mkdir()
            stream, frames = route(model)
            result = subprocess.run([runner, model, str(frames['select']), 'route'], cwd=path,
                                    input=boot+rom+bytes(4)+stream, capture_output=True,
                                    env=env, check=True, timeout=180)
            check_log(model, result.stderr)
            spec = cfg['models'][model]
            packet = struct.Struct(f"<8192s160s128s127s12s8192s{spec['width']*spec['height']*4}s")
            for i, name in enumerate(frames):
                data = packet.unpack_from(result.stdout, i*packet.size)
                if name == 'select':
                    check(f'{model}/select', observe(data, rules['fields']), {'maps': INVENTORY['select_map']})
                    continue
                target = maps[name]
                check(f'{model}/{name}', observe(data, rules['fields']),
                      dict(rules['expected'].get(name, {}), maps=target[model] if isinstance(target, dict) else target))
            verify(path, model, rom)
            if crosscheck:
                restart = path/'restart'
                restart.mkdir()
                battery = result.stdout[packet.size*len(frames):]
                if len(battery) != 8196 or struct.unpack_from('<I', battery)[0] != 8192:
                    raise ValueError('invalid battery size')
                stream, frames = inputs(json.loads((ROOT/'tests/route.json').read_text())['restart'], {})
                result = subprocess.run([runner, model, str(frames['loaded']), 'route'], cwd=restart,
                                        input=boot+rom+battery+stream, capture_output=True,
                                        env=env, check=True, timeout=90)
                check_log(model, result.stderr)
                for i, name in enumerate(frames):
                    data = packet.unpack_from(result.stdout, i*packet.size)
                    target = maps[name]
                    check(f'{model}/{name}', observe(data, rules['fields']),
                          dict(rules['expected'].get(name, {}), maps=target[model] if isinstance(target, dict) else target))
    return folder
