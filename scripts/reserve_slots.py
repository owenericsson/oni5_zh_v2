"""Test one fixed assignment with explicit conditional carry and row costs."""
from collections import Counter
from .joint_slots import rank,available,screen


def place(order,need,avoid,forced):
    if len(set(forced.values()))!=len(forced) or not set(forced.values())<=set(order):
        raise ValueError('invalid inheritance')
    spare=len(order)-need
    skip=set([s for s in reversed(order) if s in avoid and s not in forced.values()][:spare])
    it=iter(s for s in order if s not in skip and s not in forced.values())
    return [forced[i] if i in forced else next(it) for i in range(need)]


def solve(base,fail,cases,pool,initial,usage,patterns,cost,links):
    targets={n:p for p,n,_,_ in fail if p is not None}
    tables={};report=Counter();errors=Counter()
    jobs={}
    images={n:[patterns[n][i] for i in usage[n]] for n in usage}
    for n in base:
        order=rank(pool[n],cases[n],tables)
        forced={};avoid=set()
        for child,parent in targets.items():
            if parent!=n:continue
            first=sum(t==0 for t in usage[child].values())
            fresh=set(images[child][:first])-set(images[n])
            eligible=initial[child]&pool[child]
            shared=[images[n].index(x) for x in images[child][:first] if x in images[n]]
            for i,s in zip(shared,[s for s in order if s in eligible],strict=False):forced[i]=s
            if fresh:
                avoid.update([s for s in reversed(order) if s in eligible][:len(fresh)])
        if n in targets:
            parent=targets[n]
            if not n.endswith(':0'):
                preferred=(pool[parent]&initial[n])-set(tables[parent])
                order.sort(key=lambda s:s not in preferred)
            for i,t in enumerate(usage[n].values()):
                if not t and images[n][i] in images[parent]:
                    s=tables[parent][images[parent].index(images[n][i])]
                    if s in initial[n]&pool[n]:forced[i]=s
        slots=place(order,len(images[n]),avoid,forced)
        tables[n]=slots
        for index,c in enumerate(cases[n]):
            prev,free,cols,gaps,clear=c
            pairs=[(s,cols[t]) for i,(s,t) in enumerate(zip(slots,usage[n].values(),strict=True)) if prev is None or prev!=targets.get(n) or s not in tables[prev] or images[prev][tables[prev].index(s)]!=images[n][i] or s not in initial[n]]
            if prev==targets.get(n) and prev is not None:
                report['inherit']+=len(slots)-len(pairs)
            release=[available(s,c,tables) for s,d in pairs]
            deadline=[d for s,d in pairs]
            if n in targets and prev==targets[n] and n.endswith(':0'):
                if len(pairs)>=6 and pairs[5][1]==cols[0] and cols[0]-release[5]>=6448:
                    del release[5],deadline[5],pairs[5];report['row']+=1
            if n in targets and prev==targets[n] and not n.endswith(':0'):
                old=links[n,index]
                rr,dd=jobs[id(old)]
                budget=max(0,screen(rr+[old[2][0]]*6,dd+[cols[0]]*6,old[3],cost,456)-len(dd))
                while pairs and budget and pairs[0][1]==cols[0] and pairs[0][0] in pool[prev]&initial[n] and pairs[0][0] not in tables[prev]:
                    del release[0],deadline[0],pairs[0];budget-=1;report['preload']+=1
            jobs[id(c)]=release,deadline
            loaded=screen(release,deadline,gaps,cost,456)
            if loaded<len(pairs):errors[prev,n,cols.index(deadline[loaded])+1,loaded]+=1
    print(report,'remaining',sum(errors.values()),errors)
    return tables,errors
