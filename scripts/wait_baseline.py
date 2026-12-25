"""Compare two sparse RGBDS links; never emit or patch a cartridge image."""
from pathlib import Path
import sys
import tempfile

from .combined_resources import combined, fixed_gaps
from .dialogue_ticks import compile_ticks
from .prototype_build import ROOT, link
from .prototype_trace import load_inputs


EXTRA = {'WaitBaselineRead': 0xfc, 'WaitBaselineReadEnd': 0x100,
         'WaitBaselineCall': 0xd38, 'WaitBaselineCallEnd': 0xd3b}


def layout(base, probe, gaps):
    if (0xfc, 0x100) not in gaps:
        raise ValueError('occupied helper area')
    if len(base) != len(probe) or len(base) < 0xd48:
        raise ValueError('link size')
    if (base[:0xfc] != probe[:0xfc] or base[0x100:0xd38] != probe[0x100:0xd38]
            or base[0xd3b:] != probe[0xd3b:]):
        raise ValueError('outside wait sections')
    for start, end in ((0xfc, 0x100), (0xd38, 0xd3b)):
        if base[start:end] != b'\xff' * (end-start):
            raise ValueError('unexpected base section')


def control(original, helper, call):
    # Original bytes are from the authorized source, not linker fill.
    if original != bytes.fromhex('f088a7 2806 76 f088a7 20fb e1d1c1f1c9'):
        raise ValueError('native wait changed')
    if call != bytes.fromhex('cdfc00') or helper != original[:3] + b'\xc9':
        raise ValueError('CALL/read/AND/RET mismatch')
    # CALL pushes $0D3B, RET pops it without affecting Z. Both native
    # branches lie outside the replaced instruction and retain their PCs.
    for offset, target in ((3, 0xd43), (9, 0xd3e)):
        displacement = int.from_bytes(original[offset+1:offset+2], 'little', signed=True)
        if 0xd38 + offset + 2 + displacement != target:
            raise ValueError('wait branch target')


def check(batch, font):
    rom = load_inputs()[-1]
    events = list(compile_ticks(batch, font))
    with tempfile.TemporaryDirectory(dir=ROOT/'local') as tmp:
        work = Path(tmp)
        base, symbols = combined(work, events)
        probe, actual = link(work, 'wait_baseline.asm')
    if actual != {**symbols, **EXTRA} or rom[0xfc:0x100] != b'\xff'*4:
        raise ValueError('unexpected symbols or source fill')
    layout(base, probe, fixed_gaps(symbols))
    control(rom[0xd38:0xd48], probe[0xfc:0x100], probe[0xd38:0xd3b])
    print('7 changed bytes; CALL $00FC -> RET $0D3B; exit $0D43; poll $0D3E')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
