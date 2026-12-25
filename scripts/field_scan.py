"""Replay the fixed DMG approach and identify the first encounter split."""
import os
import sys
import struct
from pathlib import Path
from hashlib import sha256
from .short_witness import ROOT, build_runner, capture, reads

FRAMES = range(28520, 29961)


def verify_rng(folder):
    """Check actual reads: a VBlank can intervene before the seed write."""
    counter = seed = 0
    pending = mixed = None
    calls = []
    for frame, _, addr, v, pc, _ in struct.iter_unpack('<6I',(folder/'state-bus.bin').read_bytes()):
        if frame > 28977:
            break
        if addr not in (0xff89,0xff8b):
            continue
        if pc==0x4f9 and v==256 and not calls:
            continue
        if pc==0x2d5 and addr==0xff89:
            counter = (counter+1)%256
            if v==256+counter:
                continue
        elif pc==0x68dc and addr==0xff89 and v==counter and pending is None:
            pending = v
            continue
        elif pc==0x68df and addr==0xff8b and pending is not None and mixed is None:
            mixed = (seed+pending)%256
            if v==256+mixed:
                continue
        elif pc==0x53a and addr==0xff8b and mixed is not None:
            result = (5*mixed+1)%256
            if v==256+result:
                calls.append((frame,seed,pending,result))
                seed, pending, mixed = result, None, None
                continue
        raise ValueError((frame,hex(pc),v,counter,seed))
    if pending is not None or not calls or calls[-1][0]!=28977:
        raise ValueError('incomplete RNG trace')
    return calls


def collect():
    runner, boots, original = build_runner()
    image = (ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
    if sha256(image).hexdigest() != '1c850e3ac25cebb1b8f9fd3401972fb3ecbd74d534aee6ede1796a90df331350':
        raise ValueError('expected L')
    os.environ['ONI_FIELD_SCAN'] = '1'
    for name, rom in [('base', original), ('full', image)]:
        capture(runner, 'dmg', boots['dmg'], rom, name, FRAMES)
    return runner.parent


def check(root):
    if (root/'base-dmg/state-bus.bin').exists():
        x,y = [verify_rng(root/(k+'-dmg')) for k in ('base','full')]
        print('RNG calls through split frame',len(x),len(y),'first state difference',
              next((i,a,b) for i,(a,b) in enumerate(zip(x,y),1) if a[3]!=b[3]))
    traces = [[r for r in reads(root/(name+'-dmg')) if r[0] in FRAMES and r[1]==0x21]
              for name in ('base','full')]
    rolls = [[r for r in rows if r[2]==0x60ec] for rows in traces]
    for step, (a,b) in enumerate(zip(*rolls, strict=True), 1):
        if a[0]!=b[0] or a[14]!=b[14]:
            raise ValueError(('frame or threshold',step))
        if (a[3]>>8 < a[14]) == (b[3]>>8 < b[14]):
            continue
        frame = a[0]
        keys = [[(r[0],r[3]>>8) for r in rows if r[0]<=frame and r[2]==0x612d] for rows in traces]
        branches = [[r[2] for r in rows if r[0]==frame and r[2] in (0x6122,0x6108)] for rows in traces]
        if keys[0]!=keys[1] or len(keys[0])!=step or branches!=[[0x6122],[0x6108]]:
            raise ValueError(('inputs or branch',frame,branches))
        print('matched inputs',step,'first encounter split',frame,'rolls',a[3]>>8,b[3]>>8,'threshold',a[14])
        return
    raise ValueError('encounter split not reproduced')


if __name__=='__main__':
    check(Path(sys.argv[1]) if len(sys.argv)>1 else collect())
