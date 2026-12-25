"""Build an isolated RGBDS prototype from the pinned MBC1 original."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile

from .build_rom import ROOT, apply_patch_manifest, _write_exclusive
from .cold_boot import load_inputs
from .rom_checksums import update_checksums, verify_rom

TOOLS = ROOT/'local/m04/rgbds-1.0.4'
SIZE = 0x40000
LIMITS = {'EventCall': (0x6e88, 0x6e8b, 'cdf016'),
          'Gateway': (0x61, 0x80, 'ff'), 'Runtime': (SIZE, SIZE+0x4000, 'ff')}


def digest(data):
    return sha256(data).hexdigest()


SAMPLE = {**LIMITS, 'Columns':(0x176e,0x1774,'cd0318cde519'),
          'Open':(0xbabe,0xbac6,'0604cd1a0d0520fa'), 'Preload':(0x82,0x90,'00'),
          'Start':(0x79,0x80,'ff'),
          'NativeColumn':(0x94,0x9c,'00'),
          'ScrollCall':(0x76d2,0x76d5,'cd3419'),
          'Approach':(0x6320,0x6323,'cd1a0d'), 'MapReady':(0x1be5,0x1be8,'cd1a0d'),
          'WaitPage':(0xcd,0xd1,'00'), 'WaitTest':(0x33,0x38,'ff'),
          'WaitBranch':(0x2b,0x30,'ff'), 'RowEntry':(0x14df,0x14e2,'471601'),
          'RowPage':(0x43,0x48,'00'), 'RowTest':(0x49,0x50,'00'),
          'ChoiceRows':(0x3b,0x40,'ff'), 'NativeRows':(0x2f4c,0x2f5a,'ff'),
          'ChoiceCall':(0x14e5,0x14e8,'cd3419'), 'Pick':(0x23,0x28,'ff'),
          'Close':(0xbaab,0xbaaf,'3e01e088'), 'Release':(0xc5,0xd0,'00'),
          'Select':(0xa0,0xc0,'ff'), 'Column':(0xe0,0x100,'ff')}


def assemble(work, sample=False):
    source = 'sample.asm' if sample else 'dialogue.asm'
    if sample:
        from .prototype_resources import prepare
        prepare(work)
    return link(work, source)


def link(work, source):
    for name, args in [('rgbasm', ['-Wall','-Werror','-I',ROOT/'runtime','-o','main.o',ROOT/'runtime'/source]),
                       ('rgblink', ['-p','255','-n','main.sym','-o','-','main.o'])]:
        tool = TOOLS/name
        version = subprocess.check_output([tool,'--version'], text=True).strip()
        if version != f'{name} v1.0.4':
            raise ValueError(version)
        linked = subprocess.check_output([tool,*args],cwd=work)
    symbols = {}
    for line in (work/'main.sym').read_text().splitlines():
        if not line or line.startswith(';'):
            continue
        addr, label = line.split()
        bank, cpu = (int(x,16) for x in addr.split(':'))
        if not (bank == 0 and cpu < 0x4000 or bank > 0 and 0x4000 <= cpu <= 0x8000):
            raise ValueError(line)
        symbols[label] = cpu + max(0,bank-1)*0x4000
    return linked, symbols


def layout(rom, linked, syms, sample=False):
    source = json.loads((ROOT/'data/event-codec.json').read_bytes())['rom']
    if len(rom)!=SIZE or digest(rom)!=source or rom[0x147:0x149]!=b'\x03\x03':
        raise ValueError('not the authorized 256 KiB MBC1 source')
    patches = []
    def append(label, address, before, after):
        patches.append(dict(id=label,offset=hex(address),expected_hex=before.hex(),replacement_hex=after.hex()))
    append('capacity',0x148,b'\x03',b'\x04')
    unclaimed = bytearray(linked)
    limits = SAMPLE if sample else LIMITS
    if sample and 'GlyphScroll' in syms:
        limits={**limits,'GlyphScroll':(0x179f,0x17a2,'cd2918'),
                'MapScan':(0xc77,0xc7a,'f0905f')}
        for name in ('GlyphScrollEnd','MapScanEnd'):
            aliases=[k for k,v in syms.items() if v<0x40000 and v%256==syms[name]%256]
            if aliases!=[name]:raise ValueError(('ambiguous Gateway return',aliases))
    if 'FrameExit' in syms:
        limits={**limits,'FrameExit':(0x1bae,0x1bb1,'210600'),'MapExit':(0x1bd5,0x1bd8,'2183d0')}
    if sample and 'PageWait' in syms:
        limits = {**limits,'PageWait':(0x18c1,0x18c4,'cd1a0d')}
    if sample and 'BoxFill' in syms:
        limits = {**limits,'BoxFill':(0x1d7c,0x1da2,
            'd5c5f5cd581df160f5f041e60220faf112f57be6e06f1c7be61fb55ff12520e8c1d17b805fc9')}
    for label, (lo,hi,original) in limits.items():
        start, stop = syms[label], syms[label+'End']
        if not lo==start<stop<=hi<=len(linked) or (len(original)>2 and stop!=hi):
            raise ValueError('invalid section bounds: '+label)
        before = bytes.fromhex(original) * (stop-start if len(original)==2 else 1)
        append(label,start,before,linked[start:stop])
        unclaimed[start:stop] = b'\xff'*(stop-start)
    if unclaimed.count(255)!=len(unclaimed):
        raise ValueError('unclaimed linker output')
    # Banks 17..31 were aliases of 1..15. Restore those aliases after patching.
    manifest = dict(schema_version=1, source_rom_sha256=source, target_size=hex(SIZE*2), patches=patches)
    stage = apply_patch_manifest(rom,manifest)
    append('mirrors',SIZE+0x4000,b'\xff'*(SIZE-0x4000),stage[0x4000:SIZE])
    output = update_checksums(apply_patch_manifest(rom,manifest))
    if not verify_rom(output).passed or output[SIZE+0x4000:]!=output[0x4000:SIZE]:
        raise ValueError('invalid expanded image')
    return output, [(p['id'],p['offset'],len(p['expected_hex'])//2) for p in patches]


def build(name, sample=False, compact=None, forward=None, direct=None, empty_gateway=None,box=None,dual=None,keyed=None,probe=None,column_probe=False,release_probe=False):
    if release_probe:column_probe=True
    if column_probe and not probe:raise ValueError('column probe needs boundary traces')
    if probe and not keyed:
        raise ValueError('probe requires --keyed')
    if not re.fullmatch('[a-z0-9][a-z0-9-]{0,63}',name):
        raise ValueError('invalid build id')
    folder = ROOT/'roms/build'/name
    if folder.exists() or folder.is_symlink():
        raise FileExistsError(folder)
    rom = load_inputs()[-1]
    traces = keyed or dual or box or empty_gateway or direct or forward or compact
    if traces is not None:
        from .combined_resources import check, compile_ticks
        events = list(compile_ticks(traces, ROOT/'local/m04/fusion12.zip'))
        binary, syms = check(events, forward=forward is not None, direct=direct is not None,
                             empty=empty_gateway is not None,box=box is not None,dual=dual is not None,keyed=keyed is not None,probe=probe,column_probe=column_probe,release_probe=release_probe)
        sample = True
    else:
        with tempfile.TemporaryDirectory(dir=ROOT/'local/m04') as tmp:
            binary, syms = assemble(Path(tmp), sample)
    output, regions = layout(rom,binary,syms,sample)
    info = dict(source=digest(rom),sha256=digest(output),symbols=syms,regions=regions)
    folder.mkdir(parents=True)
    _write_exclusive(folder/'prototype.gb',output)
    _write_exclusive(folder/'layout.json',(json.dumps(info,indent=2)+'\n').encode())
    print(name,info['sha256'],regions)
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('--probe',type=Path,metavar='BOUNDARY_TRACES')
    parser.add_argument('--column-probe',action='store_true')
    phase=parser.add_mutually_exclusive_group()
    phase.add_argument('--release-probe',action='store_true')
    phase.add_argument('--resident-probe',dest='release_probe',action='store_const',const='resident')
    phase.add_argument('--cycle-probe',dest='release_probe',action='store_const',const='cycle')
    phase.add_argument('--pair-probe',dest='release_probe',action='store_const',const='pair')
    phase.add_argument('--draw-group',dest='release_probe',type=lambda name:('draw',name))
    phase.add_argument('--draw-batch',dest='release_probe',action='store_const',const='batch')
    phase.add_argument('--draw-glyph',dest='release_probe',action='store_const',const='glyph')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--sample',action='store_true')
    mode.add_argument('--compact',type=Path,metavar='BATCH_TRACES')
    mode.add_argument('--dual',type=Path,metavar='BATCH_TRACES')
    mode.add_argument('--keyed',type=Path,metavar='BATCH_TRACES')
    mode.add_argument('--box',type=Path,metavar='BATCH_TRACES')
    mode.add_argument('--forward',type=Path,metavar='BATCH_TRACES')
    mode.add_argument('--direct',type=Path,metavar='BATCH_TRACES')
    mode.add_argument('--empty-gateway',type=Path,metavar='BATCH_TRACES')
    build(**vars(parser.parse_args()))
