"""Screen pattern deadlines against measured HALT gaps, not CPU wall time."""
from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path
from .handoff import START,FIRST,ROOT,windows
from .group_preload import compile_ticks


def events(folder):
    current=None
    pending=None
    with (folder/'handoff.bin').open('rb') as f:
        while raw:=f.read(20):
            frame,dot,kind,j,v=struct.unpack('<5I',raw)
            t=frame*70224+dot
            if kind==START:
                if current:yield current
                if len(f.read(2048))!=2048:raise ValueError('map')
                current=(v,[],[])
            elif kind==FIRST:current[1].append(t)
            elif kind==START+2:
                if pending is not None:raise ValueError('nested HALT')
                pending=t
            elif kind==START+3:
                if pending is None or j not in (0x40,0x50) or t<=pending:raise ValueError('wake')
                current[2].append((pending,t))
                pending=None
    if pending is not None:raise ValueError('unclosed HALT')
    if current:yield current


def screen(releases,deadlines,gaps,cost,guard):
    loaded=0
    for a,b in gaps:
        if loaded==len(deadlines):break
        cursor=a
        while loaded<len(deadlines) and releases[loaded]<=a:
            if cursor+cost>min(b-guard,deadlines[loaded]):break
            cursor+=cost
            loaded+=1
        if loaded<len(deadlines) and deadlines[loaded]<=b:break
    return loaded


def run(root):
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    plans=defaultdict(list)
    for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        for g,_,ticks in lines:plans[g.key].extend(ticks)
    cases=[]
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            folder=root/f'{route}-{model}'
            for (n,cols,gaps),(name,a,b,free) in zip(events(folder),windows(folder,keys),strict=True):
                if keys[n-1]['group']!=name or cols[0]!=b:raise ValueError('alignment')
                first={}
                for tick,t in zip(plans[name],cols,strict=True):
                    for p in tick:first.setdefault(p,t)
                deadlines=sorted(first.values())
                if len(free)<len(deadlines):raise ValueError('capacity')
                cases.append((name,sorted(free.values()),deadlines,gaps,cols))
    if len(cases)!=218 or len({c[0] for c in cases})!=42:raise ValueError('coverage')
    for cost,guard in ((768,24),(1536,456)):
        bad=Counter();tight=Counter();carry=Counter()
        for name,rel,d,gaps,cols in cases:
            got=screen(rel,d,gaps,cost,guard)
            if got<len(d):
                bad[name,cols.index(d[got])+1]+=1
                seed=next(i for i in range(1,len(d)+1) if screen(rel[i:],d[i:],gaps,cost,guard)==len(d)-i)
                carry[name,seed]+=1
            if '13699' in name:tight[screen(rel,[d[0]]*len(d),gaps,cost,guard),got]+=1
        print(cost,guard,'misses',sum(bad.values()),'groups',len({k for k,i in bad}),'first',bad.most_common(4),'13699 pre/total',dict(tight))
        print('hypothetical prior tiles',dict(carry))


if __name__=='__main__':run(Path(sys.argv[1]))
