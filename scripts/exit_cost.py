"""Compare last original cell overwrite and earliest pool reuse after return."""
from collections import Counter
import struct,sys
from pathlib import Path
from .live_slots import START,FIRST,POOL,compile_plans,route_spans,events


def tails(folder):
    rows=[]
    with (folder/'tail.bin').open('rb') as f:
        while raw:=f.read(20):
            frame,dot,pc,j,v=struct.unpack('<5I',raw)
            if pc==START and rows:
                yield rows
                rows=[]
            rows.append((frame*70224+dot,pc,j,v))
    if rows:yield rows


def budget(span,rows,limits=None,cost=1048):
    if rows[0][:2]!=(span.stop,START):raise ValueError('return')
    cells=set(span.owned_cells)
    clear=None if cells else span.stop
    limit=None;gaps=[];pending=None
    for t,pc,j,v in rows[1:]:
        if pc==START+2:pending=t
        elif pc==START+3:
            if pending is None or t<=pending:raise ValueError('wake')
            gaps.append((pending,t));pending=None
        elif pc<START:
            cells.discard(j)
            if not cells and clear is None:clear=t
            if v in POOL and limit is None:limit=t
    if limit is None:limit=rows[-1][0]
    if clear is None:return 'uncleared',0
    if clear>=limit:return 'reuse first',0
    return 'gap',sum(max(0,((min(b,limits[a]) if limits is not None else b)-a-456)//cost) for a,b in gaps if clear<=a and b<=limit)


def run(root,maps):
    plans,needs=compile_plans();counts=Counter();misses=Counter()
    chains=Counter();slack=[]
    for m in ('dmg','sgb'):
        for r in ('east','west','auto'):
            folder=root/f'{r}-{m}'
            trace=list(events(folder))
            for i,(spans,rows) in enumerate(zip(route_spans(folder,maps/folder.name,plans),tails(folder),strict=True)):
                last=spans[-1];kind,n=budget(last,rows)
                counts[kind,n>=needs[last.group]]+=1
                if n<needs[last.group]:misses[last.group]+=1
                if n>=56:
                    chains['full']+=1
                    continue
                if i+1==len(trace) or rows[-1][1]!=START+1 or rows[-1][0]!=trace[i+1][0][0]:
                    chains['truncated']+=1;continue
                cells=set(last.owned_cells);end=last.stop;reuse=False
                for t,pc,j,v in rows+trace[i+1]:
                    if pc==FIRST:break
                    if pc<START:
                        if v in POOL:reuse=True
                        if j in cells:cells.remove(j);end=t
                else:raise ValueError('missing successor column')
                if cells or reuse:chains['unsafe']+=1
                else:
                    slack.append(t-end);chains['linked']+=1
    if sum(counts.values())!=158:raise ValueError('missing exit')
    print(counts,'failed groups',len(misses),misses.most_common(4))
    print('full-pool / chained exits',chains,'minimum clearance',min(slack,default=None))


if __name__=='__main__':run(*map(Path,sys.argv[1:]))
