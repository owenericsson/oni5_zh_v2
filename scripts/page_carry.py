"""Screen adjacent-page carry, without assigning or writing VRAM."""
from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path
from .handoff import ROOT,START,POOL,windows
from .tick_windows import events,screen,compile_ticks


def blocked(folder):
    with (folder/'handoff.bin').open('rb') as f:
        cells=None
        while raw:=f.read(20):
            frame,dot,k,j,v=struct.unpack('<5I',raw)
            t=frame*70224+dot
            if k==START:
                if cells is not None:yield changes
                cells=bytearray(f.read(2048));obj=set();changes=[]
            elif k==START+1:
                obj={s for s in POOL if (j+(v<<32))>>(s-128)&1}
            elif k<START:cells[j]=v
            elif k==START+2:changes.append((t,set(cells)&POOL|obj))
            if changes:
                if k<START and v in POOL:changes.append((t,{v}))
                if k==START+1:changes.append((t,obj))
        if cells is not None:yield changes


def spare(changes,start,free):
    slots=set(free)
    for t,refs in changes:
        if t>=start:slots-=refs
    return slots


def run(root):
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    plans=defaultdict(list)
    for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        for g,_,ticks in lines:
            for tick in ticks:plans[g.key].append(tuple(g.patterns[i] for i in tick))
    result=Counter();common={};total=0;checks=defaultdict(list);peak=Counter()
    for m in ('dmg','sgb'):
        for route in ('east','west','auto'):
            folder=root/f'{route}-{m}'
            prev=None
            for (n,cols,gaps),(name,a,b,free),changes in zip(events(folder),windows(folder,keys),list(blocked(folder)),strict=True):
                if keys[n-1]['group']!=name or b!=cols[0]:raise ValueError('identity')
                first={}
                for tick,t in zip(plans[name],cols,strict=True):
                    for tile in tick:first.setdefault(tile,t)
                deadlines=sorted(first.values());rel=sorted(free.values());total+=1
                if not name.endswith(':0'):
                    old,patterns,oc,og,od,orr,log=prev
                    base,num=name.split(':')
                    if old!=f'{base}:{int(num)-1}':raise ValueError('order')
                    for cost,guard in ((768,24),(1536,456)):
                        key=(cost,name)
                        checks[key].append((oc,og,od,orr,log,{s for s,t in free.items() if t==a}))
                        if screen(rel,deadlines,gaps,cost,guard)==len(first):continue
                        missing=[t for tile,t in first.items() if tile not in patterns]
                        need=next(i for i in range(len(missing)+1) if screen(rel[i+len(first)-len(missing):],missing[i:],gaps,cost,guard)==len(missing)-i)
                        peak[key]=max(peak[key],need)
                        result[key,need,len(set(plans[name][0])&patterns)]+=1
                prev=name,set(first),cols,gaps,deadlines,rel,changes
    if total!=218:raise ValueError('coverage')
    for key,need in peak.items():
        cost,name=key;guard={768:24,1536:456}[cost]
        common[key]=POOL.copy();positions=[]
        for oc,og,od,orr,log,free in checks[key]:
            if not need:continue
            for u,v in reversed(og):
                if u<=oc[0] or v-u<guard+need*cost:continue
                if screen(orr,od,[(x,y) for x,y in og if x<u],cost,guard)!=len(od):continue
                slots=spare(log,u,free)
                if len(slots)>=need:
                    common[key]&=slots;positions.append(sum(t<u for t in oc));break
            else:common[key].clear()
        print(*key,'peak',need,'routes',len(checks[key]),'after ticks',dict(Counter(positions)),'common before Chinese',len(common[key]) if need else 'shared','previous',len(od))
    for (key,need,reuse),count in result.items():print(*key,'routes',count,'reuse',reuse,'need',need)


if __name__=='__main__':run(Path(sys.argv[1]))
