"""Test whole-page retention against per-column reference snapshots."""
import sys
import struct
from itertools import groupby
from collections import Counter
from pathlib import Path
from .group_preload import SAMPLE,POOL,ROOT,compile_ticks,key,samples,references


def annotated(folder,follow=True):
    log=iter(struct.iter_unpack('<5I',(folder/'map-log.bin').read_bytes()))
    row=next(log,None)
    owned={}
    source=None
    moved=0
    for i,s in enumerate(SAMPLE.iter_unpack((folder/'slot-samples.bin').read_bytes())):
        if s[1]==0x6e88:owned.clear()
        writes=[]
        while row and row[0]==i:
            _,pc,j,v,drawing=row
            row=next(log,None)
            if pc==0x1851:
                if source is not None:raise ValueError('missing scroll destination')
                source=(j,v)
                continue
            if source is not None:
                src,value=source
                if (pc,drawing,j+64,v)!=(0x19fe,0,src,value):raise ValueError('scroll mismatch')
                if follow and owned.get(src)==v:
                    owned[j]=v
                    moved+=1
                else:owned.pop(j,None)
                source=None
                continue
            owned.pop(j,None)
            if drawing and pc==0x19fe:writes.append((j,v))
        if writes or s[1]==0x1774:
            if s[1]!=0x1774 or len(writes)!=2 or writes[1][0]-writes[0][0]!=32:
                raise ValueError(('not a column',i,writes))
            owned.update(writes)
        if any(s[7][j]!=v for j,v in owned.items()):raise ValueError(('map mismatch',i))
        yield s+(frozenset(owned),)
    if row or source:raise ValueError('trailing writes')
    if follow:print(folder.name,'transfers traced',moved)


def pressure(plan, rows, common):
    seen=set()
    worst=0
    first=None
    initial=None
    residual=0
    direct=0
    stable=set(POOL)
    for (group,y,ticks),(name,_,_,start,draws,_) in zip(plan,rows,strict=True):
        if group.key.rsplit(':',1)[0]!=name:raise ValueError('line ordering')
        for col,(refs,s) in enumerate(zip(ticks,draws,strict=True),1):
            if initial is None:initial=start[7]
            seen.update(refs)
            free=POOL-references(s)
            same={a for a,b in zip(initial,s[7]) if a==b}
            sprites=set(s[8][2::4])
            if s[6]&4:sprites|={v^1 for v in sprites}
            residual=max(residual,len(seen)-len(POOL-same-sprites))
            if len(s)>10:
                blocked={v for j,v in enumerate(s[7]) if j not in s[10]}|sprites
                stable-=blocked
                common.setdefault(group.key,set(POOL)).difference_update(blocked)
                direct=max(direct,len(seen)-len(POOL-blocked))
            gap=len(seen)-len(free)
            if gap>0 and first is None:first=(y,col)
            worst=max(worst,gap)
        yield (y,len(seen),len(free),first,worst,residual,direct,len(stable))
    if len(seen)!=len(group.patterns):raise ValueError('incomplete pattern use')


def run(root,mode='scroll',*,slots_only=False):
    if mode not in ('scroll','direct'):raise ValueError(mode)
    common={}
    plans={}
    by_name={}
    for r,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        b,l,h=key(r)
        plans[b,l+256*h]=(r.key,)
        by_name[r.key]=lines
    counts=Counter()
    flags=set()
    for m in ('dmg','sgb'):
        for label in ('east','west','auto'):
            folder=root/f'{label}-{m}'
            traced=(folder/'map-log.bin').exists()
            flags.add(traced)
            stream=annotated(folder,mode=='scroll') if traced else SAMPLE.iter_unpack((folder/'slot-samples.bin').read_bytes())
            rows=samples(stream,plans)
            found=[]
            for (name,_),event in groupby(rows,lambda r:(r[0],r[2][:3])):
                event=iter(event)
                for group,chunk in groupby(by_name[name],lambda x:x[0].key):
                    plan=list(chunk)
                    found.append(group)
                    outcome=tuple(pressure(plan,[next(event) for _ in plan],common))
                    counts[group,outcome]+=1
                if next(event,None) is not None:raise ValueError('extra line')
            if len(found)!=(25 if label=='auto' else 42):raise ValueError('coverage')
    if len(flags)!=1 or len({g for g,o in counts})!=42:raise ValueError('missing identity or mixed logs')
    if slots_only:
        if not traced:raise ValueError('missing map provenance')
        return common
    for (g,out),n in counts.items():
        if out[-1][-2] or g.endswith(('1348B:3','13699:0')):print(g,n,out)
    print(sum(counts.values()),'windows;',len({g for g,o in counts if o[-1][-4]}),'groups over;',
          len({g for g,o in counts if o[-1][-3]}),'over ignoring changed cells')
    if traced:
        margins={g:len(common[g])-o[-1][1] for g,o in counts}
        print(mode,'over',len({g for g,o in counts if o[-1][-2]}),'cross-route fixed over',sum(v<0 for v in margins.values()),'minimum spare',min(margins.values()))


if __name__=='__main__':run(Path(sys.argv[1]),*sys.argv[2:])
