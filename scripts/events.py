"""Observe the first village interactions without modifying the cartridge."""
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from .cold_boot import ROOT, check_log, checked, compile_runner, load_inputs
from .rom_address import to_offset
from .route import check, digest, inputs, observe


def one(rows, pc):
    hits = [r for r in rows if r[2] == pc]
    if len(hits) != 1:
        raise ValueError(f'PC {pc:04X}: expected one hit, got {len(hits)}')
    return hits[0]


def reads(rows, rom):
    result = []
    for i, row in enumerate(rows):
        if row[2] != 0x2030:
            continue
        if (row[3] != 0x46 or i+1 == len(rows) or rows[i+1][2] != 0x2031
                or rows[i+1][7] != row[7] or rows[i+1][1] != row[1]):
            raise ValueError(f'frame {row[0]}: incomplete LD B,(HL)')
        # SameBoy includes high controller bits. Keep the five-bit selector here.
        bank, cpu, value = row[1] & 31, row[7], rows[i+1][5] >> 8
        if rom[to_offset(bank, cpu)] != value:
            raise ValueError(f'frame {row[0]}: wrong byte at {bank:02X}:{cpu:04X}')
        result.append((bank, cpu, value))
    return result


def verify_trace(raw, rom, graph):
    if len(raw) % 18:
        raise ValueError('truncated event trace')
    rows = list(struct.iter_unpack('<9H', raw))
    if graph['paths']['talk']['window'][1] >= graph['paths']['again']['window'][0]:
        raise ValueError('overlapping interaction windows')
    bank = graph['bank']
    table = int(graph['table_cpu'], 16)
    setup = [r for r in rows if r[0] < graph['paths']['talk']['window'][0]]
    low, high = (one(setup, pc) for pc in (0x6b95, 0x6b98))
    if ((low[4] >> 8) | (high[4] & 0xff00)) != table - 0x4000:
        raise ValueError('map event table mismatch')
    trigger = int(graph['trigger_cpu'], 16)
    triplet = [graph['event'], 0xf4, graph['object_slot']]
    source = [(bank, trigger+i, b) for i, b in enumerate(triplet)]
    loaded = reads(setup, rom)
    if not any(loaded[i:i+3] == source for i in range(len(loaded))):
        raise ValueError('missing map trigger triplet')
    pointer = table + 2*(graph['event']-1)
    offset = to_offset(bank, pointer)
    script = 0x4000 + int.from_bytes(rom[offset:offset+2], 'little')
    if pointer != int(graph['pointer_cpu'], 16) or script != int(graph['script_cpu'], 16):
        raise ValueError('event pointer mismatch')
    for name in ('talk', 'again'):
        path = graph['paths'][name]
        start, end = path['window']
        part = [r for r in rows if start <= r[0] <= end]
        obj, match, slot = (one(part, pc) for pc in (0x61e9, 0x68fc, 0x6946))
        if (obj[0] != path['object'] or not obj[4] & 0x10 or obj[7] & 255 != triplet[2]
                or match[5] >> 8 != triplet[0] or match[6] != triplet[2]*256 + triplet[1]
                or match[7] != int(graph['trigger_ram'], 16)+3
                or slot[0] != path['entry'] or slot[7] != pointer-0x4000):
            raise ValueError(f'{name}: object or event selection mismatch')
        dispatch = [(r[0], r[4] >> 8) if r[2] == 0x6960 else (r[0], r[7])
                    for r in part if r[2] in (0x6960, 0x69af)]
        expected = [(frame, int(v, 16)) for frame, pair in zip(
            (path['entry'], path['dispatch_57']), graph['dispatch'], strict=True) for v in pair]
        if dispatch != expected:
            raise ValueError(f'{name}: dispatch mismatch')
        seq = reads(part, rom)
        if (len(seq) != graph['reads'] or [x[1] for x in seq[:3]] != [pointer, pointer+1, script]
                or max(r[0] for r in part if r[2] == 0x2030) != path['last_read']
                or digest(b''.join(struct.pack('<BHB', *x) for x in seq)) != graph['reads_sha256']):
            raise ValueError(f'{name}: script read sequence mismatch')


def capture(codec=False):
    import os
    cfg, _, archive, boots, rom = load_inputs()
    graph = json.loads((ROOT/'data/village-entry.json').read_text())
    checked('village original', rom, graph['rom_sha256'])
    rules = json.loads((ROOT/'data/route.json').read_text())
    maps = json.loads((ROOT/'tests/route-maps.json').read_text())
    case = json.loads((ROOT/'tests/route.json').read_text())
    out = ROOT/'local/m03'
    if out.resolve() != out:
        raise ValueError('unexpected private path')
    out.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='village-', dir=out))
    print(folder.relative_to(ROOT), flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        runner = compile_runner(Path(tmp), archive, cfg['sameboy'], events=True)
        for model, boot in boots.items():
            stream, frames = inputs(case['new'], case['wait_before'].get(model, {}))
            path = folder/model
            path.mkdir()
            result = subprocess.run([runner, model, str(frames['again']), 'route'], cwd=path,
                                    env=dict(os.environ, ONI_NAME_TRACE='1') if codec else None,
                                    input=boot+rom+bytes(4)+stream[:2*frames['again']],
                                    capture_output=True, check=True, timeout=120)
            check_log(model, result.stderr)
            spec = cfg['models'][model]
            packet = struct.Struct(f"<8192s160s128s127s12s8192s{spec['width']*spec['height']*4}s")
            for name in ('village', 'near', 'talk', 'close', 'again'):
                data = packet.unpack_from(result.stdout, list(frames).index(name)*packet.size)
                if codec and name == 'talk':
                    with (path/'font-name.bin').open('xb') as out:
                        out.write(data[0][2048:2048+80*16]+data[5][4096:4102])
                target = maps[name]
                check(f'{model}/{name}', observe(data, rules['fields']),
                      dict(rules['expected'].get(name, {}), maps=target[model] if isinstance(target, dict) else target))
            raw = (path/'events.bin').read_bytes()
            verify_trace(raw, rom, graph)
            print(f'PASS {model}: 5 checkpoints; talk + again; trace SHA-256 {digest(raw)}')
    return folder
