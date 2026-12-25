"""Bound the constant per-tile cost for initial pages under measured wakes."""
import json,sys
from pathlib import Path
from collections import defaultdict
from .tick_windows import ROOT,events,windows,screen,compile_ticks


def ceiling(free, deadlines, gaps, guard=456):
    lo,hi=0,1+max((v-u for u,v in gaps),default=0)//4
    while hi-lo>1:
        mid=(lo+hi)//2
        if screen(free,deadlines,gaps,4*mid,guard)==len(deadlines):lo=mid
        else:hi=mid
    return lo*4


def run(root):
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    plans=defaultdict(list);limits=defaultdict(list)
    for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        for g,_,ticks in lines:plans[g.key].extend(ticks)
    total=0
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            folder=root/f'{route}-{model}'
            for (n,cols,gaps),(name,a,b,free) in zip(events(folder),windows(folder,keys),strict=True):
                if keys[n-1]['group']!=name or cols[0]!=b:raise ValueError('alignment')
                total+=1
                if not name.endswith(':0'):continue
                first={}
                for tick,t in zip(plans[name],cols,strict=True):
                    for i in tick:first.setdefault(i,t)
                d=sorted(first.values());r=sorted(free.values())
                if len(r)<len(d):raise ValueError('capacity')
                cap=ceiling(r,d,gaps)
                got=screen(r,d,gaps,1536,456)
                limits[name,model].append((cap,cols.index(d[got])+1 if got<len(d) else None))
    if total!=218:raise ValueError('coverage')
    print('openings',sum(map(len,limits.values())),'minimum',min(v for rows in limits.values() for v,_ in rows))
    for key,rows in limits.items():
        if min(rows)[0]<1536:print(*key,len(rows),min(rows))


if __name__=='__main__':run(Path(sys.argv[1]))
