"""Measure the final observed release of each slot before the first column."""
from collections import Counter
import json
from pathlib import Path
import struct
import sys
from .dialogue_tiles import ROOT,prepare

POOL=set(range(128,184))
START=65536
FIRST=START+0x176e
END=START+0x6e8b


def schedule(release,deadline,need):
    # Best case only: all CPU time available, no IRQ or video stalls.
    if len(release)<need:return None
    finish=0
    for at in sorted(release.values())[:need]:finish=max(at,finish)+192*4
    return deadline-finish


def windows(path,keys):
    active=waiting=False
    with (path/'handoff.bin').open('rb') as f:
        while raw:=f.read(20):
            frame,dot,pc,j,v=struct.unpack('<5I',raw)
            now=frame*70224+dot
            if pc==START:
                if waiting:raise ValueError('missing first column')
                name=keys[v-1]['group']
                if active==name.endswith(':0'):raise ValueError(('boundary',name))
                initial=f.read(2048)
                if len(initial)!=2048 or (active and initial!=cells):raise ValueError('map drift')
                cells=bytearray(initial)
                counts=Counter(cells)
                active=waiting=True
                start=now
                release={s:now for s in POOL if not counts[s]}
                sprites=set()
                last=now
            elif pc==END:
                if waiting or not active:raise ValueError('bad return')
                active=False
            elif pc==FIRST:
                if waiting:
                    if now<last:raise ValueError('deadline clock')
                    yield name,start,now,release.copy()
                    waiting=False
            elif pc in (START+2,START+3):
                continue
            elif pc==START+1:
                mask=j+(v<<32)
                new={s for s in POOL if mask>>(s-128)&1}
                for s in sprites-new:
                    if not counts[s]:release[s]=now
                for s in new:release.pop(s,None)
                sprites=new
            else:
                old=cells[j]
                if old!=v:
                    counts[old]-=1
                    counts[v]+=1
                    cells[j]=v
                    if old in POOL-sprites and not counts[old]:release[old]=now
                    release.pop(v,None)
            if waiting:
                if now<last:raise ValueError(('clock',name,now,last))
                last=now
    if active:raise ValueError('truncated')


def run(root):
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    needs={g.key:len(g.patterns) for g in prepare(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip')[2]}
    common={k:POOL.copy() for k in needs}
    observed=[]
    for m in ('dmg','sgb'):
        for label in ('east','west','auto'):
            p=root/f'{label}-{m}'
            ref=struct.iter_unpack('<6Q',(p/'window.bin').read_bytes())
            for (name,a,b,free),(n,t,bg,refs,writes,u) in zip(windows(p,keys),ref,strict=True):
                if name!=keys[n-1]['group'] or writes or (a//70224,b//70224)!=(t,u):raise ValueError('window')
                common[name].intersection_update(free)
                observed.append((name,a,b,free))
    if len(observed)!=218 or {r[0] for r in observed}!=needs.keys():raise ValueError('coverage')
    bad=Counter();slacks=[];gaps=[]
    guaranteed={k:{s:10**9 for s in common[k]} for k in needs}
    for name,a,b,free in observed:
        candidates={s:free[s] for s in common[name]}
        for s,t in candidates.items():guaranteed[name][s]=min(guaranteed[name][s],b-t)
        margin=schedule(candidates,b,needs[name])
        if margin is None:bad[name]+=1;continue
        slacks.append((margin,name))
        if sum(t==a for t in candidates.values())<needs[name]:
            gaps.append((b-sorted(candidates.values())[needs[name]-1],name))
    print('capacity misses',bad,'late windows',len(gaps),'minimum dots',min(gaps,default=None))
    print('optimistic misses',Counter(k for t,k in slacks if t<0),'minimum slack dots',min(slacks,default=None))
    fixed=[]
    for k,slots in guaranteed.items():
        if len(slots)<needs[k]:continue
        order=sorted(slots.values(),reverse=True)[:needs[k]]
        fixed.append((min(t-768*i for i,t in enumerate(reversed(order),1)),k))
    print('common order failures',sum(t<0 for t,k in fixed),'tightest',sorted(fixed)[:3])


if __name__=='__main__':run(Path(sys.argv[1]))
