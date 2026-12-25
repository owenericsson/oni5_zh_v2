"""DMG short-route scanline diagnostic. Not a replacement for short_witness."""
import os
import struct
import sys
from pathlib import Path
from .short_layers import ROOT, LABELS, WINDOW, packets, build_runner, capture, sha256, L


def collect():
    runner, boots, original = build_runner()
    candidate = (ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
    if sha256(candidate).hexdigest() != L:
        raise ValueError('candidate')
    os.environ['ONI_CLOSE_SCAN'] = '1'
    for name, image in zip(LABELS, (original, candidate), strict=True):
        capture(runner, 'dmg', boots['dmg'], image, name)
    return runner.parent


def verify(root, layers, normal):
    for frame in (15673, 16113):
        maps = []
        for label in LABELS:
            folder = root/(label+'-dmg')
            if (folder/'frames.bin').read_bytes() != (normal/folder.name/'frames.bin').read_bytes():
                raise ValueError('instrumentation changed replay')
            writes = []
            lines = {}
            for n, addr, value, pc, ly, sy, sx in struct.iter_unpack('<7I', (folder/'close-scan.bin').read_bytes()):
                if abs(n-frame) > 1:
                    continue
                if (sy,sx) != (16,8) or addr in lines or pc not in (0xcdd,0xce8,0xcfa,0xd05):
                    raise ValueError('unexpected redraw')
                writes.append((addr,value,pc))
                # SameBoy frame boundary is at the start of VBlank, LY 144.
                lines[addr] = (n-frame)*154 + (ly+10)%154 - 10
            if len(lines) != 396:
                raise ValueError('incomplete redraw')
            maps.append(writes)
            old, now, new = [d[16811:] for n,d in packets(layers/(label+'OBJ-dmg'),WINDOW) if abs(n-frame)<=1]
            ties = 0
            for y in range(144):
                seen_old = False
                for x in range(20):
                    i = 640*y + x*32
                    a,b,c = (data[i:i+32] for data in (old,now,new))
                    if a == b == c:
                        continue
                    delta = lines[0x9841+x+32*(y//8)] - y
                    ties += delta == 0
                    if b not in (a,c) or (b == c and (seen_old or delta>0)) or (b == a and delta<0):
                        raise ValueError((label,frame,x*8,y,'unexpected fetch'))
                    seen_old |= b == a
            print(label,frame,'same-line distinguishable fetches',ties)
        if maps[0] != maps[1]:
            raise ValueError('redraw sequence mismatch')


if __name__ == '__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else collect(),
           ROOT/'local/m04/witness-z4dp6wgk', ROOT/'local/m04/witness-8jpi2bgd')
