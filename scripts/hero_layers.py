"""DMG Hero: explain strict differences, without replacing the historical gate."""
import os
import struct
import sys
from collections import Counter
from pathlib import Path
from .short_layers import ROOT, L, sha256, packets, build_runner, capture
from .short_witness import HERO_FRAMES, reads, expected, font

LABELS = ('before', 'hero')


def collect():
    runner, boots, original = build_runner()
    candidate = (ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
    if sha256(candidate).hexdigest() != L:
        raise ValueError('candidate')
    os.environ.update(ONI_CLOSE_SCAN='1', ONI_INPUT_EDGES='1', ONI_PHASE_TICKS='1')
    for layer in ('normal', 'OBJ', 'BG'):
        for var in ('ONI_HIDE_OBJ', 'ONI_HIDE_BG'):
            os.environ.pop(var, None)
        if layer != 'normal':
            os.environ['ONI_HIDE_'+layer] = '1'
        for name, image in zip(LABELS, (original, candidate), strict=True):
            capture(runner, 'dmg', boots['dmg'], image, name+layer, HERO_FRAMES)
    return runner.parent


def pixels(frame, x, y, width, height):
    start = 16811 + 640*y + 4*x
    return b''.join(frame[i:i+4*width] for i in range(start, start+640*height, 640))


def actors(original, candidate, background, x, y, height):
    # Same X: the lower OAM index wins. Use original tile bytes, including
    # the other walk pose, and the original frame's background.
    out = bytearray(pixels(background,x,y,16,height))
    for j in reversed(range(8192,8208,4)):
        top,left,tile,flags = candidate[j:j+4]
        if flags or tile%2 or original[16*tile:16*tile+32]!=candidate[16*tile:16*tile+32]:
            raise ValueError('actor pattern')
        for r in range(16):
            row = top-16+r-y
            if not 0<=row<height:
                continue
            lo,hi = original[16*tile+2*r:16*tile+2*r+2]
            for c in range(8):
                col = left-8+c-x
                ink = ((lo>>(7-c))&1)+2*((hi>>(7-c))&1)
                if ink and 0<=col<16:
                    i = 4*(row*16+col)
                    out[i:i+4] = bytes([(0,170,255,0)[ink]])*3+b'\0'
    return out


def verify(root, timing):
    normal = [root/(k+'normal-dmg') for k in LABELS]
    refs = [ROOT/'local/m04/witness-f4qwxnu4'/(k+'-dmg') for k in LABELS]
    frames = [dict(packets(d,HERO_FRAMES)) for d in normal]
    glyphs = font()
    results = Counter()
    traces, maps = [], []
    for k, folder, ref in zip(LABELS, normal, refs, strict=True):
        ticks = timing/(k+'-dmg') if timing else folder
        raw = (ref/'frames.bin').read_bytes()
        if any((p/'frames.bin').read_bytes()!=raw for p in (folder,ticks)):
            raise ValueError('capture changed')
        writes = [r for r in struct.iter_unpack('<7I',(folder/'close-scan.bin').read_bytes()) if r[0]>=18744]
        if len(writes)!=324 or any((sy,sx)!=(96,248) or (ly<144 and ly<=((addr//32*8-sy)%256)+7) for _,addr,_,_,ly,sy,sx in writes):
            raise ValueError('write overlap')
        maps.append([r[1:4] for r in writes])
        trace = []
        for (n,pc,cycles),r in zip(struct.iter_unpack('<3I',(ticks/'phase-ticks.bin').read_bytes()),reads(ticks),strict=True):
            if n in HERO_FRAMES and pc in (0x18cb,0x6e8b,0x176e,0x186a):
                trace.append((pc,r[5:7],r[10:12],n,cycles))
        traces.append(trace)
    if maps[0]!=maps[1] or len(traces[0])!=20:
        raise ValueError('map or event count')
    for x,y in zip(*traces,strict=True):
        if x[:3]!=y[:3] or y[3]-x[3]!=int(x[3]==18749):
            raise ValueError(('event',x,y))
    elapsed = []
    for trace in traces:
        tail = [(pc,n,n*70224+d) for pc,_,_,n,d in trace if n>=18728]
        if [row[0] for row in tail]!=[0x18cb,0x6e8b,0x176e,0x176e,0x176e]:
            raise ValueError('confirmation sequence')
        elapsed.append([(n-tail[1][1],t-tail[1][2]) for _,n,t in tail[2:]])
    delta = [(y[0]-x[0],y[1]-x[1]) for x,y in zip(*elapsed,strict=True)]
    if any(abs(n)>2 or abs(t)>140448 for n,t in delta):
        raise ValueError('duration limit')
    print('return to next cursors: frame/dot deltas',delta)
    a,b = frames
    if (refs[0]/'frames.bin').read_bytes()[-8196:]!=(refs[1]/'frames.bin').read_bytes()[-8196:]:
        raise ValueError('save')
    streams = [packets(root/(k+layer+'-dmg'),HERO_FRAMES) for layer in ('OBJ','BG') for k in LABELS]
    for f,records in zip(HERO_FRAMES,zip(*streams,strict=True),strict=True):
        u,v,w,z = [d for _,d in records]
        if not (a[f][:16811]==u[:16811]==w[:16811] and b[f][:16811]==v[:16811]==z[:16811]):
            raise ValueError(('layer state',f))
        if a[f][12716:12722]!=b[f][12716:12722]:
            raise ValueError('name field')
        target = bytearray(a[f][16811:])
        bg = bytearray(u[16811:])
        if 18448<=f<=18745:
            region = expected(f,'dmg',glyphs,'Hero')
            for r in range(48):
                i = 640*(r+8)+32
                target[i:i+576] = bg[i:i+576] = region[576*r:576*r+576]
        for j,(x,y) in enumerate(zip(a[f][8192:8352],b[f][8192:8352])):
            if x!=y and not (j%4==2 and ((2<=j//4<=9 and x^y==4) or (j//4==39 and {x,y}=={204,216}))):
                raise ValueError(('unexpected OAM',f,j))
        if f==18750:
            if a[f-1][16811:]!=b[f][16811:] or a[f][16811:]!=b[f+1][16811:] or w[16811:]!=z[16811:]:
                raise ValueError('next reveal')
            continue
        if bg!=v[16811:]:
            raise ValueError(('background',f))
        for slot,width in ((2,16),(39,8)):
            pos = 8192+slot*4
            x,y = b[f][pos+1]-8,b[f][pos]-16
            height = min(16,144-y)
            if x>=160 or height<=0:
                continue
            fields = slice(pos,pos+width//2)
            if a[f][fields]==b[f][fields]:
                continue
            crop = pixels(b[f],x,y,width,height)
            if slot==2:
                if any(actors(a[f],d,u,x,y,height)!=pixels(d,x,y,width,height) for d in (a[f],b[f])):
                    raise ValueError(('actor composite',f))
            elif not any(a[n][fields]==b[f][fields] and pixels(a[n],x,y,width,height)==crop
                         for n in HERO_FRAMES if abs(n-f)<=32):
                raise ValueError(('arrow',f))
            for row in range(height):
                i = 640*(y+row)+4*x
                target[i:i+width*4] = crop[row*width*4:(row+1)*width*4]
            results[slot]+=1
        if target!=b[f][16811:]:
            raise ValueError(('unexplained',f))
    print('matched poses',results,'writes',len(maps[0]))
    for trace in traces:
        print([(hex(pc),n,d) for pc,_,_,n,d in trace if n>=18728])


if __name__=='__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else collect(), Path(sys.argv[2]) if len(sys.argv)>2 else None)
