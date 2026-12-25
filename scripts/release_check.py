"""Join old-cell extinction with high-level release sites on keyed baseline."""
from collections import Counter
from bisect import bisect_left
import os, json, sys, struct
from pathlib import Path
from .keyed_check import ROOT, build_runner, route_input, capture, sha256
from .live_slots import events,route_spans,START,POOL,FIRST
from .exit_cost import tails


def spans(p):
    tr=list(events(p))
    groups=route_spans(p,ROOT/'local/m04/witness-qsf1oizl'/p.name)
    for i,(ss,tail) in enumerate(zip(groups,tails(p),strict=True)):
        for s in ss:
            cells=set(s.owned_cells); clear=s.cleared
            rows=tr[i]+tail+(tr[i+1] if i+1<len(tr) else [])
            for t,pc,j,v in rows:
                if t<=s.first: continue
                if clear is None and t>s.stop and pc<START:
                    cells.discard(j)
                    if not cells: clear=t
                if clear and t>clear and (pc==FIRST or (pc<START and v in POOL)):break
            if clear is None:raise ValueError(s.group)
            yield s,clear,t


def run(existing=None):
    if not existing:
        image=(ROOT/'roms/build/keyed-abi/prototype.gb').read_bytes()
        if sha256(image).hexdigest()!='8ff7008da47d505c55403dc68eb5dd358e18b53d9da92cd5695a0e3bf2215afb':raise ValueError('image')
        os.environ['ONI_RELEASE']='1'
        runner,boots,_=build_runner();root=runner.parent
        routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    else:root=Path(existing)
    count=Counter();bad=[]
    for model in ('dmg','sgb'):
        for label in ('east','west','auto'):
            if not existing:
                stream=route_input(routes[label],model)
                capture(runner,model,boots[model],image,label,[len(stream)//2],stream)
            p=root/f'{label}-{model}'
            trace=[(f*70224+d,sp>>16 if pc==0x1bbc else pc,ime) for f,d,pc,ime,sp in struct.iter_unpack('<5I',(p/'release.bin').read_bytes())]
            for s,clear,limit in spans(ROOT/'local/m04/witness-z30hfre8'/p.name):
                i=bisect_left(trace,(s.first,))
                if trace[i][:2]!=(s.first,0x176e):raise ValueError(('clock',p.name,s.group))
                hooks=[(t,pc,ime) for t,pc,ime in trace[i:bisect_left(trace,(limit,))] if pc in (0x17fe,0x1a59,0x1be5)]
                if not hooks or hooks[0][0]<clear or not hooks[0][2]:
                    bad.append((p.name,s.group,clear//70224,[(hex(pc),t-clear,ime) for t,pc,ime in hooks[:2]],[(hex(pc),t-clear) for t,pc,_ in trace[bisect_left(trace,(clear,)):bisect_left(trace,(limit,))][:4]]))
                else:count[hex(hooks[0][1])]+=1
    print(count,'misses',len(bad),bad[:2])
    if bad or sum(count.values())!=218:raise ValueError('release coverage')


if __name__=='__main__':run(*sys.argv[1:])
