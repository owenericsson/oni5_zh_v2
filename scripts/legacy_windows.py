"""Read-only diagnostics for the L historical windows; keep strict gates separate."""
from collections import Counter
import struct
import os
import sys
from pathlib import Path
from .phase_check import clock
from .field_return import build_runner, inputs, capture, digest
from .dialogue_semantics import L
from .short_witness import ROOT, FRAMES, HERO_FRAMES, reads, expected, font
from .choice_witness import frames, options, palette_index, route

DATA = ROOT/'local/m04'
SGB = DATA/'witness-6p8s65yg'
BG = DATA/'witness-xtthr3cd'


def dialogue(hero):
    ns = HERO_FRAMES if hero else FRAMES
    labels = ('before','hero') if hero else ('source','short')
    size = 246187
    glyphs = font()
    bg = []
    events = []
    for label in labels:
        path = SGB/(label+'-sgb')
        plain = (path/'frames.bin').read_bytes()
        data = (BG/path.name/'frames.bin').read_bytes()
        bg.append(data)
        if len(data)!=len(ns)*size+8196 or len(data)!=len(plain):
            raise ValueError('size')
        for j,n in enumerate(ns):
            z = j*size
            if data[z:z+16811]!=plain[z:z+16811]:
                raise ValueError(('layer',label,n))
        events.append([(r[2],r[5:7],r[10:12]) for r in reads(path)
                       if r[0] in ns and r[2] in (0x176e,0x186a,0x6e8b)])
    if not events[0] or events[0]!=events[1]:
        raise ValueError(('events',labels))
    a,b = bg
    for j,n in enumerate(ns):
        z = j*size
        x,y = bytearray(a[z+16811:z+size]), b[z+16811:z+size]
        if n in (15673,16113):
            sequences = []
            for label,data in zip(labels,bg):
                raw = (BG/(label+'-sgb')/'close-scan.bin').read_bytes()
                seq = [(addr,v,pc) for f,addr,v,pc,*_ in struct.iter_unpack('<7I',raw) if abs(f-n)<=1]
                sequences.append(seq)
                for row in range(144):
                    old = False
                    for col in range(20):
                        i = z+16811+4*((40+row)*256+48+col*8)
                        u,v,w = [data[t:t+32] for t in (i-size,i,i+size)]
                        if u==v==w:
                            continue
                        if v not in (u,w) or (old and v==w):
                            raise ValueError(('wipe',label,n,row,col))
                        old |= v==u
            if len(sequences[0])!=396 or sequences[0]!=sequences[1]:
                raise ValueError(('redraw',n))
            continue
        if 15452<=n<15673 or 15891<=n<16113 or 18448<=n<=18745:
            region = expected(n,'sgb',glyphs,'Hero') if hero else expected(n,'sgb',glyphs)
            for r in range(48):
                i = 4*(256*(r+48)+56)
                x[i:i+576] = region[r*576:r*576+576]
        if n in (18754,18758):
            if y!=a[z-size+16811:z] or x!=b[z+size+16811:z+2*size]:
                raise ValueError(('next glyph',n))
        elif x!=y:
            raise ValueError(('background',n))
    print('SGB',labels,len(ns),'frames, semantic events',len(events[0]))


def compare(model,branch):
    ns = frames(model,branch)
    if model=='sgb':
        w,h,off,start = 256,224,40*256+48,30968
        source,target = [SGB/f'{k}-{branch}-sgb' for k in ('base','pick')]
        skip = 0
    else:
        w,h,off,start = 160,144,0,30965
        source = DATA/f'witness-s8d2liyl/base-{branch}-dmg'
        target = DATA/f'witness-pyoep1_i/{branch}-dmg'
        skip = 4
    size = 16811+4*w*h
    a,b = [(d/'frames.bin').read_bytes() for d in (source,target)]
    b = b[skip*size:]
    if len(a)!=len(b) or len(b)!=len(ns)*size+8196 or a[-8196:]!=b[-8196:]:
        raise ValueError('packets or battery')
    areas = list(options(model))
    bad,other,invalid = [],[],[]
    end = route(model,branch)[1]['inn_exit']-1
    for j,n in enumerate(ns):
        z = j*size
        x,y = bytearray(a[z+16811:z+size]),b[z+16811:z+size]
        if start<=n<end:
            actual = b''.join(y[i:i+96] for i in [4*(off+(40+r)*w+8) for r in range(32)])
            if actual not in areas:
                invalid.append(n)
            area = areas[palette_index(model,branch,n,a[z+8423])]
            for r in range(32):
                i = 4*(off+(40+r)*w+8)
                x[i:i+96] = area[r*96:r*96+96]
                if x[i:i+96]!=y[i:i+96] and n not in bad:
                    bad.append(n)
        if x!=y:
            diff = [i//4-off for i in range(0,len(x),4) if x[i:i+4]!=y[i:i+4]]
            other.append((n,min(i%w for i in diff),max(i%w for i in diff),min(diff)//w,max(diff)//w,len(diff)))
    print(model,branch,'invalid glyphs',invalid[:5],'palette timing',len(bad),'other',Counter(t[1:] for t in other).most_common(6))
    restored = [n for j,n in enumerate(ns) if n>=end and b[j*size:j*size+8192]==b[:8192]]
    if invalid or not restored or restored[-1]!=ns[-1]:
        raise ValueError(('glyph or restore',model,branch))
    print('first difference',other[:1],'first VRAM recovery',restored[0])


def collect_ticks():
    os.environ['ONI_PHASE_TICKS'] = '1'
    runner,boots,original = build_runner()
    image = (ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
    if digest(image)!=L:
        raise ValueError('expected L')
    for model in ('sgb','dmg'):
        for branch in ('no','yes'):
            for label,rom in [('base',original),('pick',image)]:
                stream,marks = route(model,branch)
                offset = 0
                if model=='dmg' and label=='pick':
                    extra = inputs({'fight':'A*27 _300'}, {})[0]
                    stream[58000:58000] = extra
                    offset = len(extra)//2
                ns = sorted(n+offset for n in marks.values() if n>=marks['price'])
                capture(runner,model,boots[model],rom,label+'-'+branch,ns,stream)
    return runner.parent


def farewell(folder,offset):
    rows,ticks = clock(folder)
    calls = [i for i,r in enumerate(rows) if r[0]>=31360+offset and r[2]==0xd1a and r[8]==0x199d]
    if len(calls)!=144 or len({(rows[i][1],rows[i][7],rows[i][11]) for i in calls})!=1:
        raise ValueError(('farewell calls',folder,len(calls)))
    a,b = calls[0],calls[-1]
    return rows[a][0],rows[b][0]-rows[a][0],ticks[b]-ticks[a]


def timing(root):
    failed = []
    for model in ('sgb','dmg'):
        for branch in ('no','yes'):
            tag = branch+'-'+model
            x = farewell(root/('base-'+tag),0)
            y = farewell(root/('pick-'+tag),1380 if model=='dmg' else 0)
            print(tag,x,y,'delta',y[1]-x[1],y[2]-x[2])
            if abs(y[1]-x[1])>2 or abs(y[2]-x[2])>140448:
                failed.append(tag)
    if failed:
        raise ValueError(('ADR-006 farewell',failed))


if __name__=='__main__' and len(sys.argv)>1:
    timing(collect_ticks() if sys.argv[1]=='--capture' else Path(sys.argv[1]))
elif __name__=='__main__':
    dialogue(False)
    dialogue(True)
    for m in ('sgb','dmg'):
        for br in ('yes','no'):
            compare(m,br)
