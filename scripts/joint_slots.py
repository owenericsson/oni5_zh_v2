"""Conservative fixed-table replay across both pages and event returns."""
from collections import Counter,defaultdict
from graphlib import TopologicalSorter
import json,sys
from pathlib import Path
from .exit_cost import budget,tails
from .live_slots import route_spans,compile_plans,events as map_events,START,FIRST
from .tick_windows import ROOT,events,windows,compile_ticks,screen


def available(slot,case,tables):
    prev,free,cols,_,clear=case
    return max(free[slot],clear) if slot in tables.get(prev,()) else free[slot]


def rank(pool,cases,tables):
    usable=pool.intersection(*(set(c[1]) for c in cases))
    return sorted(usable,key=lambda s:(max(available(s,c,tables)-c[2][0] for c in cases),s))


def reserve_bound(old,candidates,need):
    if need>len(old):raise ValueError('previous capacity')
    return min(len(candidates),len(old|candidates)-need)


def run(root,maps,cost=1048,conservative=0,inspect=0,draw_order=False):
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    plans,needs=compile_plans();usage=defaultdict(dict);ticks=Counter();patterns={};initial={}
    for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        for group,_,line in lines:
            name=group.key
            patterns[name]=group.patterns
            for tick in line:
                for i in (tick if draw_order else sorted(tick)):usage[name].setdefault(i,ticks[name])
                ticks[name]+=1
    cases=defaultdict(list);pool={};graph=TopologicalSorter();links={}
    for m in ('dmg','sgb'):
        for r in ('east','west','auto'):
            folder=root/f'{r}-{m}';prev=None
            if inspect>=4:
                from .shadow import ceilings
                limits,returns=ceilings(folder,cost,456 if inspect==4 else inspect)
            if inspect==3:
                from .clock_floor import bounds
                limits=bounds(folder)
            timed=zip(events(folder),windows(folder,keys),strict=True)
            pending=set()
            for spans,tail,rows in zip(route_spans(folder,maps/folder.name,plans),tails(folder),map_events(folder),strict=True):
                for idx,span in enumerate(spans):
                    (n,cols,gaps),(name,a,b,free)=next(timed)
                    if inspect>=3:gaps=[(x,min(y,limits[x])) for x,y in gaps]
                    if not (span.group==name==keys[n-1]['group'] and b==cols[0]==span.first and len(cols)==ticks[name]):raise ValueError('alignment')
                    pool.setdefault(name,set(span.slots)).intersection_update(span.slots)
                    initial.setdefault(name,set(span.slots)).intersection_update(s for s,t in free.items() if t==a)
                    graph.add(name,*([prev] if prev else []))
                    clear=a
                    if idx:
                        clear=spans[idx-1].cleared
                        if clear is None:raise ValueError('live page')
                    elif prev:
                        for t,pc,j,v in rows:
                            if pc==FIRST:break
                            if pc<START and j in pending:pending.remove(j);clear=t
                        if pending:raise ValueError('live event')
                    if prev:links[name,len(cases[name])]=cases[prev][-1]
                    cases[name].append((prev,free,cols,gaps,b if conservative else clear));prev=name
                pending=set(spans[-1].owned_cells)-{j for t,pc,j,v in tail if pc<START}
                original=budget(spans[-1],tail)[1]
                adjusted=budget(spans[-1],tail,returns,cost)[1] if inspect>=4 else original
                if (original>=56)!=(adjusted>=56):print('chain change',folder.name,prev,original,adjusted)
                if adjusted>=56:prev=None
            if next(timed,None) is not None:raise ValueError('surplus windows')
    tables={};fail=Counter()
    for name in graph.static_order():
        slots=rank(pool[name],cases[name],tables)[:needs[name]]
        if len(slots)!=needs[name] or len(usage[name])!=needs[name]:raise ValueError(('capacity',name))
        tables[name]=slots
        for case in cases[name]:
            prev,free,cols,gaps,_=case
            release=[available(s,case,tables) for s in slots]
            deadline=[cols[i] for i in usage[name].values()]
            loaded=screen(release,deadline,gaps,cost,456)
            if loaded<len(slots):fail[prev,name,cols.index(deadline[loaded])+1,loaded]+=1
    if len(tables)!=42 or sum(map(len,cases.values()))!=218:raise ValueError('coverage')
    print('failed',sum(fail.values()),'groups',len({k[1] for k in fail}))
    for key,count in fail.most_common(12):print(count,*key)
    if inspect:
        for prev,name in sorted({k[:2] for k in fail if k[0] is not None}):
            early={patterns[name][i] for i,t in usage[name].items() if not t}
            fresh=early-set(patterns[prev])
            candidates=pool[name]&initial[name]
            old=pool[prev].intersection(*(set(c[1]) for c in cases[prev]))
            print(name,'old',needs[prev],len(old),'first/new',len(early),len(fresh),'outside',len(candidates-set(tables[prev])),'max',reserve_bound(old,candidates,needs[prev]),'common',len(old&candidates))
    if inspect>=2:
        from .reserve_slots import solve
        return solve(tables,fail,cases,pool,initial,usage,patterns,cost,links)
    return tables,fail


if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),*map(int,sys.argv[3:]))
