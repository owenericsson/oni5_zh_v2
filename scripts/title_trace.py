"""Join committed title VRAM stores to observed source reads and a stable display."""

from collections import namedtuple
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from .cold_boot import ROOT, checked, check_log, compile_runner, load_inputs, png
from .rom_address import to_offset


Write = namedtuple('Write', 'frame ly dest value rom0 romx pc op af bc de hl sp prev src bank read stack')
FORMAT = struct.Struct('<17H12s')
TAIL = 8192 + 160 + 128


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unpack(data):
    require(len(data) > TAIL and (len(data) - TAIL) % FORMAT.size == 0, 'bad trace length')
    rows = [Write(*r) for r in FORMAT.iter_unpack(data[:-TAIL])]
    return rows, data[-TAIL:-288], data[-288:-128], data[-128:]


def history(rows):
    last, links = {}, []
    for index, row in enumerate(rows):
        links.append(last.get(row.src))  # Use the version before this write, not frame-end WRAM.
        last[row.dest] = index
    return last, links


def provenance(rows, links, index, rom, expected):
    chain = []
    while index is not None:
        r = rows[index]
        where = f'frame {r.frame} PC={r.pc:04x} dest={r.dest:04x}'
        require(r.rom0 & 15 == 0 and 0 < r.pc < 0x4000 and r.prev + 1 == r.pc
                and rom[r.prev:r.pc+1] == b'\x2a\x12' and r.op == 0x12,
                f'{where}: not LD A,(HL+) / LD (DE),A')
        require(r.src + 1 == r.hl and r.dest == r.de and r.read == r.value == r.af >> 8 == expected,
                f'{where}: read/register/store mismatch')
        require(0xc000 <= r.sp < 0xdfff, f'{where}: stack outside WRAM')
        state = r._asdict()
        state['stack'] = r.stack[:0xe000-r.sp].hex()
        state['record'] = index
        chain.append(state)
        if 0x4000 <= r.src < 0x8000:
            offset = to_offset(r.bank & 15 or 16, r.src)
            require(rom[offset] == expected, f'{where}: ROM mismatch')
            state['offset'] = offset
            return chain
        require(0xc500 <= r.src < 0xc600, f'{where}: unobserved source {r.src:04x}')
        index = links[index]
    raise ValueError('missing earlier buffer write')


def check_call(r, rom, entry, ret):
    # Only the immediate return word is interpreted; saved data is not a backtrace.
    require(int.from_bytes(r.stack[:2], 'little') == ret, 'unexpected stack return')
    offset = to_offset(r.romx & 15 or 16, ret - 3)
    require(rom[offset:offset+3] == struct.pack('<BH', 0xcd, entry), 'CALL target mismatch')


def locate(io, vram, x, y):
    lcdc, scy, scx = io[0x40], io[0x42], io[0x43]
    require(lcdc & 0xa1 == 0x81, 'expected active BG without window')
    x, y = (x + scx) % 256, (y + scy) % 256
    require(not (x % 8 or y % 8), 'glyph not tile aligned')
    address = (0x9c00 if lcdc & 8 else 0x9800) + (y // 8)*32 + x // 8
    tile = vram[address - 0x8000]
    base = 0x8000 if lcdc & 16 or tile >= 128 else 0x9000
    return address, tile, base + tile*16


def verify_pixels(tile, pixels, width, xy, model):
    x, y = (a+b for a, b in zip(xy, model['origin']))
    for row in range(8):
        low, high = tile[2*row:2*row+2]
        for col in range(8):
            shift = 7-col
            color = ((low >> shift) & 1) + 2*((high >> shift) & 1)
            pos = ((y+row)*width + x+col)*4
            require(pixels[pos:pos+4].hex() == model['rgbx'].get(str(color)),
                    f'pixel mismatch ({x+col},{y+row})')


def analyze(folder, pixels, rom, config, model, spec):
    rows, vram, oam, io = unpack((folder / 'writes.bin').read_bytes())
    last, links = history(rows)
    machine = config[model]
    def addr(key):
        return int(config[key], 16)

    cell, tile, pattern = locate(io, vram, *config['xy'])
    require((cell, tile, pattern) == (addr('map'), addr('tile'), addr('pattern')), 'title mapping changed')
    glyph = vram[pattern-0x8000:pattern-0x8000+16]
    verify_pixels(glyph, pixels, spec['width'], config['xy'], machine)
    paths = {}
    for kind, start, count in [('map', cell, 5), ('pattern', pattern, 16)]:
        for i in range(count):
            dest = start+i
            require(dest in last, f'missing store {dest:04x}')
            index = last[dest]
            r = rows[index]
            require(r.pc == addr('store') and r.frame == machine[kind+'_frame']
                    and r.src == addr(kind+'_buffer')+i, f'{dest:04x}: copy changed')
            check_call(r, rom, addr('copy_entry'), addr(kind+'_return'))
            path = provenance(rows, links, index, rom, vram[dest-0x8000])
            if kind == 'map':
                source = path[-1]
                require(source['bank'] & 15 == config['map_source_bank'] and source['src'] == addr('map_source')+i,
                        f'{dest:04x}: title resource cursor changed')
            paths[f'{dest:04x}'] = path

    files = {'map9800.bin': vram[0x1800:0x1c00], 'map9c00.bin': vram[0x1c00:],
             'patterns.bin': vram[:0x1800], 'oam.bin': oam,
             'screen.png': png(pixels, spec['width'], spec['height'])}
    for name, data in files.items():
        (folder / name).write_bytes(data)
    registers = {name: io[reg] for name, reg in zip(
        ('LCDC', 'STAT', 'SCY', 'SCX', 'LY', 'BGP', 'WY', 'WX'), (64, 65, 66, 67, 68, 71, 74, 75))}
    summary = {'model': model, 'frame': config['frame'], 'registers': registers,
               'rgbx': spec['rgbx_sha256'], 'writes': len(rows), 'paths': paths,
               'sha256': {f: hashlib.sha256(data).hexdigest() for f, data in files.items()}}
    (folder / 'trace.json').write_text(json.dumps(summary, indent=2) + '\n')


def trace_titles():
    cfg, cache, archive, boots, rom = load_inputs()
    config = json.loads((ROOT / 'data/title-trace.json').read_text())
    require(config['rom_sha256'] == cfg['rom_sha256'] and config['frame'] == cfg['frame'], 'baseline mismatch')
    out = Path(tempfile.mkdtemp(prefix='trace-', dir=cache))
    frame = str(config['frame'])
    try:
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            runner = compile_runner(Path(tmp), archive, cfg['sameboy'], trace=True)
            for model, boot in boots.items():
                spec = cfg['models'][model]
                folder = out / model
                folder.mkdir()
                result = subprocess.run([runner, model, frame, frame], input=boot+rom, cwd=folder,
                                        capture_output=True, timeout=60)
                (folder / 'core.log').write_bytes(result.stderr)
                result.check_returncode()
                check_log(model, result.stderr)
                checked(model, result.stdout, spec['rgbx_sha256'])
                analyze(folder, result.stdout, rom, config, model, spec)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f'trace-title: {exc}; evidence {out.relative_to(ROOT)}') from exc
    print(f'PASS 2/2 title traces, 5 map cells + 16 pattern bytes each; {out.relative_to(ROOT)}')
