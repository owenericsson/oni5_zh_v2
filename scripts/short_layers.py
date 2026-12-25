"""Isolate historical DMG short-route rendering differences without changing guest state."""
import os,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from .short_witness import ROOT,FRAMES,capture,build_runner
from .dialogue_semantics import L

WINDOW=range(15300,16141)
SIZE=108971
LABELS=('source','short')


def collect():
    runner,boots,rom=build_runner()
    candidate=(ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
    if sha256(candidate).hexdigest()!=L:raise ValueError('candidate')
    for layer in ('normal','OBJ','BG'):
        for var in ('ONI_HIDE_OBJ','ONI_HIDE_BG'):os.environ.pop(var,None)
        if layer!='normal':os.environ['ONI_HIDE_'+layer]='1'
        for label,image in zip(LABELS,(rom,candidate)):
            capture(runner,'dmg',boots['dmg'],image,label+layer,WINDOW)
    return runner.parent


def packets(path,frames):
    with (path/'frames.bin').open('rb') as file:
        for f in frames:
            data=file.read(SIZE)
            if len(data)!=SIZE:raise ValueError('truncated capture')
            yield f,data
        if len(file.read())!=8196:raise ValueError('battery size')

def verify(root):
    old=ROOT/'local/m04/witness-8jpi2bgd'
    refs=[packets(old/(label+'-dmg'),FRAMES) for label in LABELS]
    streams=[packets(root/(k+l+'-dmg'),WINDOW) for l in ('normal','OBJ','BG') for k in LABELS]
    count=Counter();history={};changes={};remainders=[]
    for records in zip(*streams,strict=True):
        f=records[0][0];a,b,u,v,w,z=[d for _,d in records]
        if a[:16811]!=u[:16811] or a[:16811]!=w[:16811] or b[:16811]!=v[:16811] or b[:16811]!=z[:16811]:raise ValueError(('layer state',f))
        for j,(x,y) in enumerate(zip(a[8192:8352],b[8192:8352])):
            if x==y:continue
            if j%4!=2:raise ValueError(('position/flags',f,j))
            if j//4==39 and {x,y}=={204,216}:count['arrow']+=1
            elif not (2<=j//4<=9 and x^y==4):raise ValueError(('unexpected tile',f,j))
        for j,d in enumerate((a,b)):
            for slot in (2,8):
                k=8192+slot*4;tile=d[k+2];key=(j,slot)
                if changes.get(key)!=tile:history.setdefault(key,[]).append(f);changes[key]=tile
        if f not in FRAMES:continue
        for ref,actual in zip(refs,(a,b)):
            if next(ref)!=(f,actual):raise ValueError(('original replay',f))
        # Outside the text box, compare actual RGBA, not end-of-frame tiles.
        start=16811+640*56
        if a[start:]!=b[start:]:count['below']+=1
        if u[start:]!=v[start:]:remainders.append(f)
        if w[start:]!=z[start:]:count['objects']+=1
        if f in (15447,15679,16119):
            diff=lambda x,y:{i for i in range(56*160,144*160) if x[16811+4*i:16815+4*i]!=y[16811+4*i:16815+4*i]}
            if diff(u,v):raise ValueError(('background',f))
            print(f,'normal/isolated object differences',len(diff(a,b)),len(diff(w,z)))
            for slot in (2,8):
                k=8192+slot*4
                if a[k+2]==b[k+2]:continue
                y,x=b[k]-16,b[k+1]-8
                def crop(frame):
                    return b''.join(frame[16811+640*r+4*x:16811+640*r+4*x+64] for r in range(y,y+16))
                if not any(crop(t)==crop(b) and t[k:k+8]==b[k:k+8] for n,t in packets(root/'sourcenormal-dmg',WINDOW) if abs(n-f)<=32):raise ValueError(('pose',f,slot))
    print(count,'background residual frames',remainders)
    for k,edges in history.items():
        print(k,'intervals',Counter(y-x for x,y in zip(edges[1:],edges[2:])))
    if remainders!=[15673,16113]:raise ValueError('changed transition frames')
    wanted={r+i for r in remainders for i in (-1,0,1)}
    base,test=[{f:v[start:] for f,v in packets(root/(label+'OBJ-dmg'),WINDOW) if f in wanted} for label in LABELS]
    for f in remainders:
        if any(base[n]!=test[n] for n in (f-1,f+1)):raise ValueError('transition endpoints')
        phase=Counter()
        for i in range(0,len(base[f]),4):
            colors=[base[n][i:i+4] for n in (f-1,f+1)]
            x,y=base[f][i:i+4],test[f][i:i+4]
            if x not in colors or y not in colors:raise ValueError('unexpected transition pixel')
            if x!=y:phase['old' if y==colors[0] else 'new']+=1
        print(f,phase)


if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else collect()
    print(root)
    verify(root)
