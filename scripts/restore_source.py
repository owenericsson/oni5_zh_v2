"""M04R-05: recover the original dialogue font and audit committed VRAM stores."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from .cold_boot import ROOT, checked, check_log, compile_runner, load_inputs
from .event_keys import route_input
from .group_preload import SAMPLE

BASE = 0x8800
SIZE = 56 * 16
STORE = struct.Struct('<17H12s')  # trace.h: registers, last LD A,(HL+), stack
TAIL = 8192 + 160 + 128
# Original-ROM cold boots, same route inputs as the separate keyed sample set.
TRACES = {
    'east-dmg': '2ac2c067db3049ab5c2dd561ab97599627bca7820e0545d5a53ff795d6ccca86',
    'west-dmg': '08e78de68fae4a40c4298930bca670e7e1e85ae29338af3e9e7c9d08341985b2',
    'auto-dmg': 'd7816eb202ad068160c03c2cb0f90ecacfe371be6150f15887fcba6c688230cd',
    'east-sgb': 'f3bf1bb7c49bf5dd70c27e11f236cb07d2036ca7f634bebda5c22d5bb72bbf50',
    'west-sgb': '3836d757d2c68ac685face2a4f3f472b700ab6d2edb6e30f36d87fb2259fdb80',
    'auto-sgb': '1c93429d53bb7d284d955f38c1614a6bdd2202310a7cfa031551c320bf050ae0',
}


def decode(rom, header, limit):
    """$1EFF/$1EA0: separate MSB-first commands and literals; stop mid-run."""
    length = int.from_bytes(rom[header:header+2], 'big')
    if length < 0x8000 or not 0 < limit <= 1280:
        raise ValueError('expected long font header and bounded prefix')
    start = header + 2
    literal = end = start + (length & 0x7fff) + 1
    out, sources = bytearray(), []
    bit = 0

    def bits(count):
        nonlocal bit
        value = 0
        for _ in range(count):
            pos = start + bit // 8
            if pos >= min(end, len(rom)):
                raise ValueError('command overflow')
            value = 2 * value + ((rom[pos] >> (7 - bit % 8)) & 1)
            bit += 1
        return value

    def size():
        kind = bits(2)
        return (0, 1, 5, 21)[kind] + bits((0, 2, 4, 7)[kind])

    while len(out) < limit:
        kind = 0 if not bits(1) else 1 + bits(1)
        if kind == 2:
            count = 1 + size()
            distance = 0
        else:
            distance = 1 + bits(max(1, (len(out) - 1).bit_length()))
            if distance > len(out):
                raise ValueError('invalid font back-reference')
            count = 2 if kind else 3 + size()
        for _ in range(min(count, limit - len(out))):
            if distance:
                sources.append(BASE + len(out) - distance)
                out.append(out[-distance])
            else:
                if literal >= len(rom):
                    raise ValueError('truncated literal')
                sources.append(0x4000 + literal % 0x4000)
                out.append(rom[literal])
                literal += 1
    return bytes(out), sources, bit


def restore(rom):
    # Logical $23:$5CA4 mirrors physical $03:$5CA4 in the verified 256 KiB ROM.
    checked('original', rom, json.loads((ROOT/'data/original.json').read_bytes())['sha256'])
    font, sources, _ = decode(rom, 0xdca4, 1280)
    codec = json.loads((ROOT/'data/event-codec.json').read_bytes())
    checked('M03 font', font, codec['font_sha256'])
    pool, origins, used = decode(rom, 0xdca4, SIZE)
    if (pool != font[:SIZE] or origins != sources[:SIZE] or used != 3500
            or [s for s in origins if s < BASE] != list(range(0x5fa2, 0x6047))):
        raise ValueError('font prefix provenance')
    if pool[::2] != pool[1::2]:
        raise ValueError('lossy plane folding')
    return pool, origins


def samples(raw, pool, expected):
    count = last = 0
    for sample in SAMPLE.iter_unpack(raw):
        frame, pc = sample[:2]
        if frame < last or sample[-1] != pool:
            raise ValueError(f'snapshot #{count+1} frame {frame} pc ${pc:04X}')
        last = frame
        count += 1
    if count != expected:
        raise ValueError(f'sample coverage {count}/{expected}')
    return count


def audit(raw, model, pool, origins):
    rows = [r for r in STORE.iter_unpack(memoryview(raw)[:-TAIL]) if BASE <= r[2] < BASE+SIZE]
    sgb = model == 'sgb'
    last = 383 if sgb else 105
    for r in rows:
        if r[0] > last:
            raise ValueError(f'unexpected write frame {r[0]} pc ${r[6]:04X} at ${r[2]:04X}')
    if len(rows) != (4576 if sgb else 2688):
        raise ValueError('boot write coverage')
    initial = rows[2*SIZE:3*SIZE]
    if (initial[0][0], initial[-1][0]) != ((144, 156) if sgb else (93, 105)):
        raise ValueError('font load timing')
    for i, (r, source) in enumerate(zip(initial, origins, strict=True)):
        pc = 0x1ebe if source < BASE else 0x1ee7
        if (r[2:4] != (BASE+i, pool[i]) or r[5:7] != (0x23, pc)
                or r[13:17] != (pc-1, source, 0x23, pool[i])):
            raise ValueError(f'font provenance at ${BASE+i:04X}')
    if sgb:
        for i, r in enumerate(rows[-SIZE:]):
            if (not 381 <= r[0] <= 383 or r[2:4] != (BASE+i, pool[i])
                    or r[6] != 0x528 or r[14] != 0xc000+i or r[16] != pool[i]):
                raise ValueError(f'SGB reload at ${BASE+i:04X}')
    if raw[-TAIL+0x800:-TAIL+0x800+SIZE] != pool:
        raise ValueError('final VRAM')
    return len(rows), last


def run(witness, traces):
    cfg, _, archive, boots, rom = load_inputs()
    pool, origins = restore(rom)
    print('pool', sha256(pool).hexdigest(), 'plane', sha256(pool[::2]).hexdigest())
    routes = json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    fresh = traces is None
    if fresh:
        traces = Path(tempfile.mkdtemp(prefix='restore-', dir=ROOT/'local/m04'))
        print(traces.relative_to(ROOT), flush=True)
        runner = compile_runner(traces, archive, cfg['sameboy'], trace=True)
    for name, digest in TRACES.items():
        route, model = name.split('-')
        stream = route_input(routes[route], model)
        frames = len(stream)//2
        folder = traces/name
        if fresh:
            folder.mkdir()
            result = subprocess.run([runner, model, str(frames), 'route'], cwd=folder,
                                    input=boots[model]+rom+bytes(4)+stream, timeout=300,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
            check_log(model, result.stderr)
        raw = (folder/'writes.bin').read_bytes()
        writes, last = audit(raw, model, pool, origins)
        checked(name, raw, digest)
        count = samples((witness/name/'slot-samples.bin').read_bytes(), pool,
                        {'east': 3243, 'west': 3221, 'auto': 2036}[route])
        print(name, 'samples', count, 'stores', writes, 'last', last, 'end', frames)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('witness', type=Path)
    parser.add_argument('traces', type=Path, nargs='?', help='omit to replay original ROM')
    run(**vars(parser.parse_args()))
