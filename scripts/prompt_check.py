"""DMG east: isolate the A edge at the final glyph and after the prompt."""
from .wait_budget import ROOT, build_runner, batch, route_input, sha256, L, capture, reads
import os,sys
from pathlib import Path

FRAMES=list(range(10050,10131))+[10200]
SIZE=16811+92160

def collect():
    os.environ.update(ONI_EVENT_TIMING='1',ONI_SEMANTICS='1',ONI_INPUT_EDGES='1',ONI_PHASE_TICKS='1')
    runner,boots,rom=build_runner()
    candidate=(ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
    if sha256(candidate).hexdigest()!=L:raise ValueError('image')
    for label,image,f in [('native',rom,10101),('edge',candidate,10101),('idle',candidate,None),('later',candidate,10112),('visible',candidate,10117)]:
        stream=bytearray(route_input(batch['routes']['east'],'dmg')[:20400])
        if stream[20200:20212:2]!=bytes([16])*6:raise ValueError('fixed pulse')
        stream[20200:]=bytes(200)
        if f:stream[2*f-2:2*f+10:2]=bytes([16])*6
        capture(runner,'dmg',boots['dmg'],image,label,FRAMES,stream)
    return runner.parent


def load(root,label):
    p=root/(label+'-dmg');data=(p/'frames.bin').read_bytes()
    if len(data)!=SIZE*len(FRAMES)+8196:raise ValueError('frame count')
    return {f:data[i*SIZE:(i+1)*SIZE] for i,f in enumerate(FRAMES)},[r for r in reads(p) if 10050<=r[0]<=10200]

def arrow(frame):
    return b''.join(frame[16811+4*(160*y+76):16811+4*(160*y+84)] for y in range(57,62))


def verify(root):
    native,_=load(root,'native')
    on,off=map(arrow,(native[10068],native[10067]))
    if on==off:raise ValueError('missing reference arrow')
    for label,expected in [('native',(10066,10068,[10108])),('edge',(10101,10102,[])),
                           ('idle',(10107,10116,[])),('later',(10107,10116,[10119])),
                           ('visible',(10107,10116,[10124]))]:
        frames,rows=load(root,label)
        start,=[x[0] for x in rows if x[2]==0x186a and x[11]==0x3544]
        seen=next(f for f in range(10065,10131) if arrow(frames[f])==on)
        accepted=[x[0] for x in rows if x[2]==0x18cb and x[11]==0x3544]
        if (start,seen,accepted)!=expected or any(arrow(frames[f])!=off for f in range(10065,seen)):
            raise ValueError((label,start,seen,accepted))
        if label!='native':
            text=lambda f:frames[f][16811+8*640:16811+48*640]
            if text(10095)==text(10096) or any(text(f)!=text(10096) for f in range(10097,seen+1)):
                raise ValueError('last visible text change')
        print(label,start,seen,accepted)


if __name__=='__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else collect())
