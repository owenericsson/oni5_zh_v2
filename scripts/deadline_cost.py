"""Price a serial preload without replacing the native map writer."""
import json
import struct
import sys
from collections import Counter
from pathlib import Path
from .handoff import ROOT,windows


def suffix(rows,start):
    if rows[-1][1]!=0x176e or rows[0][0]>start:raise ValueError('incomplete trace')
    irq=polls=stores=0
    for i,((t,pc,mode),(u,nxt,_)) in enumerate(zip(rows,rows[1:])):
        if u<=t:raise ValueError('clock')
        if t<start:continue
        if pc in range(0x40,0x61,8):irq+=1
        if pc in (0x1d8c,0x1d46):stores+=1
        if (pc,nxt) in ((0x1d89,0x1d85),(0x1d43,0x1d3f)):
            if i<2 or rows[i-2][1]!=nxt or u-rows[i-2][0]!=32:raise ValueError('poll')
            polls+=u-max(start,rows[i-2][0])
    return polls,stores,irq


def run(root):
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    name=keys[21]['group']
    if name!='EV-57-ROM13699:0':raise ValueError('key changed')
    from .dialogue_tiles import prepare
    group,=[g for g in prepare(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip')[2] if g.key==name]
    report=Counter();last_row=Counter()
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            folder=root/f'{route}-{model}'
            (a,b,free),=[(a,b,f) for k,a,b,f in windows(folder,keys) if k==name]
            rows=[(f*70224+d,pc,m) for f,d,pc,m,_ in struct.iter_unpack('<5I',(folder/'deadline.bin').read_bytes())]
            if (rows[0][0],rows[-1][0])!=(a,b):raise ValueError('alignment')
            releases=sorted(free.values())[:len(group.patterns)]
            if len(releases)!=len(group.patterns):raise ValueError('capacity')
            margin,n,start=min((b-t-768*i,i,t) for i,t in enumerate(reversed(releases),1))
            polls,writes,irq=suffix(rows,start)
            report[model,n,b-start,margin,polls,writes,irq,768*n-polls]+=1
            begin=max(t for t,pc,_ in rows if pc==0x1d83)
            finish=max(t for t,pc,_ in rows if pc==0x1d9c)
            body=[pc for t,pc,_ in rows if begin<=t<finish]
            if body.count(0x1d8c)!=18 or set(body)&set(range(0x40,0x61,8)):raise ValueError('unexpected final row')
            last_row[model,finish-begin]+=1
    print('model tiles dots slack poll_dots map_stores IRQ deficit_dots : routes')
    for key,count in report.items():print(*key,':',count)
    print('final row body dots',dict(last_row))
    from .group_preload import compile_ticks
    lines,=[ls for r,ls in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip') if r.key==name.split(':')[0]]
    first={}
    for i,refs in enumerate((refs for g,_,ticks in lines if g.key==name for refs in ticks),1):
        for pattern in refs:first.setdefault(pattern,i)
    if set(first)!=set(range(len(group.patterns))):raise ValueError('pattern coverage')
    print('last ten by first-use tick',dict(Counter(sorted(first.values())[-10:])))


if __name__=='__main__':run(Path(sys.argv[1]))
