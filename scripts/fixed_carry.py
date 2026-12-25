"""Construct per-transition slot witnesses; no writes to emulator or ROM."""
import json,sys
from collections import defaultdict
from pathlib import Path
from . import column_pressure
from .page_carry import ROOT,blocked,spare,windows,events,compile_ticks,screen


def order(pool,observations):
    usable=pool.intersection(*(set(free) for free,cols,gaps,log in observations))
    return sorted(usable,key=lambda s:(max(free[s]-cols[0] for free,cols,_,_ in observations),s))


def check(case,slots, ticks, gaps=None):
    free,cols,all_gaps,_=case
    return screen([free[s] for s in slots],[cols[i] for i in ticks],all_gaps if gaps is None else gaps,1536,456)==len(ticks)


def solve(prev,nxt,first,second,pool1,pool2,need):
    candidates=set(pool2)
    for old,new in zip(prev,nxt,strict=True):
        _,cols,gaps,log=old
        a=min(new[0].values())
        viable=[u for u,v in gaps if cols[0]<u<cols[-1] and v-u>=need*1536+456]
        if not viable:return 'no gap'
        candidates&=spare(log,max(viable),{s for s,t in new[0].items() if t==a})
    ranked=order(pool1,prev)
    carry=sorted(candidates,key=lambda s:ranked.index(s) if s in ranked else len(ranked),reverse=True)[:need]
    oldslots=[s for s in ranked if s not in carry][:len(first)]
    if len(carry)<need or len(oldslots)<len(first):return 'capacity'
    # Prefer slots outside the entire old page before overwriting any old tile.
    rest=order(pool2-set(carry),nxt)
    rest.sort(key=lambda s:s in oldslots)
    rest=rest[:len(second)-need]
    if len(rest)+need!=len(second):return 'next capacity'
    positions=[]
    for old,new in zip(prev,nxt,strict=True):
        _,cols,gaps,log=old
        for u,v in reversed(gaps):
            if not cols[0]<u<cols[-1] or v-u<need*1536+456:continue
            if not set(carry)<=spare(log,u,set(carry)):continue
            if check(old,oldslots,first,[(x,y) for x,y in gaps if x<u]):break
        else:return 'previous deadline'
        positions.append(sum(t<u for t in cols))
        # Never recycle previous Chinese slots in a pre-first-column gap.
        free,times,_,_=new
        safe={s:max(t,times[0]) if s in oldslots else t for s,t in free.items()}
        if not check((safe,*new[1:]),rest,second[need:]):return 'next deadline'
    return dict(previous=oldslots,next=carry+rest,advance=carry,after=positions)


def run(root,maps):
    common=column_pressure.run(maps,slots_only=True)
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    plans=defaultdict(list);cases=defaultdict(list)
    for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        for g,_,ticks in lines:plans[g.key].extend(ticks)
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            p=root/f'{route}-{model}'
            for (n,cols,gaps),(name,a,b,free),log in zip(events(p),windows(p,keys),blocked(p),strict=True):
                if keys[n-1]['group']!=name or b!=cols[0] or len(cols)!=len(plans[name]):raise ValueError('alignment')
                if min(free.values())!=a:raise ValueError('no initially free slot')
                cases[name].append((free,cols,gaps,log))
    if sum(map(len,cases.values()))!=218:raise ValueError('coverage')
    def usage(name):
        first={}
        for i,tick in enumerate(plans[name]):
            for tile in sorted(tick):first.setdefault(tile,i)
        return first
    report={}
    for name in plans:
        base,num=name.split(':')
        if not int(num):continue
        old=f'{base}:{int(num)-1}'
        x,y=usage(old),usage(name)
        need=max(next(i for i in range(len(y)+1) if screen(sorted(f.values())[i:],[c[t] for t in list(y.values())[i:]],g,1536,456)==len(y)-i) for f,c,g,_ in cases[name])
        if not need:continue
        if any(not check(case,order(common[old],[case])[:len(x)],list(x.values())) for case in cases[old] if len(order(common[old],[case]))>=len(x)):
            print(name,'previous page fails without carry')
            report[name]='previous page fails without carry'
            continue
        result=solve(cases[old],cases[name],list(x.values()),list(y.values()),common[old],common[name],need)
        if isinstance(result,dict):
            print(name,'advance',list(map(hex,result['advance'])),'after',result['after'])
            result.update(previous_ids=list(x),next_ids=list(y))
        else:print(name,result)
        report[name]=result
    return report


if __name__=='__main__':
    result=run(Path(sys.argv[1]),Path(sys.argv[2]))
    if len(sys.argv)>3:
        with Path(sys.argv[3]).open('x') as f:json.dump(result,f,indent=2)
