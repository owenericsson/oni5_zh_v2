"""Natural scrolling text, including partial rows, palette changes and teardown."""
import argparse
from pathlib import Path
from .short_witness import LINES, font, build_runner, capture, reads
from .tile_plan import compose, Stage, plan, candidate_slots

FRAMES = range(1728,2841)
PALETTES = {'dmg': ('ffffff00','aaaaaa00','55555500','00000000'),
            'sgb': ('fff7e700','b5b55200','94311800','21181000')}


def raster(glyphs, paper, ink):
    canvas = bytearray(paper*144*80)
    for line,text in enumerate(LINES['Scroll']):
        for col,c in enumerate(text):
            bits = int.from_bytes(glyphs[c],'big')
            for i in range(144):
                if bits & (1<<(143-i)):
                    p = ((line*16+2+i//12)*144+col*12+i%12)*4
                    canvas[p:p+4] = ink
    return canvas


def pattern_schedule(glyphs, model):
    rows = [compose(glyphs[c] for c in line) for line in LINES['Scroll']]
    step, = plan([Stage('Scroll',sum(rows,()),1,2,0)],candidate_slots())
    starts = (1759,1887,2016,2144,2272 if model=='dmg' else 2273)
    first = {}
    for frame,row in zip(starts,rows,strict=True):
        for tile in row:
            first.setdefault(tile,frame)
    if len(step.restore)!=48:
        raise ValueError('unexpected scroll allocation')
    return [(addr-0x8000,tile,first[tile],2814+step.restore.index(addr)//16)
            for addr,tile in step.loads]


def check_patterns(original, actual, schedule, n, model):
    target = bytearray(original)
    for offset,tile,start,end in schedule:
        if start<=n<end:
            target[offset:offset+16] = tile
    if target!=actual:
        i = next(i for i,v in enumerate(target) if actual[i]!=v)
        raise ValueError(f'{model} {n} pattern {0x8000+i:04x}')


def check(source, sample, model):
    w,h,off = (160,144,0) if model=='dmg' else (256,224,40*256+48)
    size = 16811+4*w*h
    a,b = [(d/'frames.bin').read_bytes() for d in (source,sample)]
    if len(a)!=len(b) or len(a)!=len(FRAMES)*size+8196:
        raise ValueError('incomplete scroll trace')
    colors = list(map(bytes.fromhex,PALETTES[model]))
    glyphs = font()
    schedule = pattern_schedule(glyphs,model)
    pages = [raster(glyphs,colors[0],c) for c in colors]
    marks = [[(t[0],t[10],t[11],t[14]) for t in reads(d) if t[8]==0x76d5 and t[2]==pc
              and t[6]==0xd365] for d,pc in ((source,0x1934),(sample,0x61))]
    if len(marks[0])!=8 or marks[0]!=marks[1]:
        raise ValueError(f'{model} scroll cursor {marks}')
    for j,n in enumerate(FRAMES):
        base = j*size
        start = base+16811
        target = bytearray(a[start:base+size])
        if a[base+8192:base+8352]!=b[base+8192:base+8352]:
            raise ValueError(f'{model} {n} OAM')
        for reg in (0x40,0x42,0x43,0x47):
            if a[base+8352+reg]!=b[base+8352+reg]:
                raise ValueError(f'{model} {n} register {reg}')
        if 1760<=n<=2805:
            scroll = a[base+8418]
            page = pages[a[base+8423]>>6]
            for row in range(min(80,scroll)):
                pos = (off+(144-scroll+row)*w+8)*4
                target[pos:pos+576] = page[row*576:row*576+576]
        if target!=b[start:base+size]:
            i = next(i for i,v in enumerate(target) if v!=b[start+i])
            raise ValueError(f'{model} {n} pixel {i//4%w},{i//4//w}: {target[i]} != {b[start+i]}')
        check_patterns(a[base:base+6144],b[base:base+6144],schedule,n,model)
    print(model,len(FRAMES),'scroll frames, 8 cursors, OAM, pattern restore PASS')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('image',type=Path)
    parser.add_argument('--model', choices=('dmg','sgb'))
    args = parser.parse_args()
    runner,boots,original = build_runner()
    for m,boot in boots.items():
        if args.model and m!=args.model:
            continue
        capture(runner,m,boot,original,'base',FRAMES)
        capture(runner,m,boot,args.image.read_bytes(),'scroll',FRAMES)
        check(runner.parent/('base-'+m),runner.parent/('scroll-'+m),m)
