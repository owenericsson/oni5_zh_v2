"""Compare the probe against the compact build. Refuse even one shifted tick."""
import json
from pathlib import Path
import sys

from .event_keys import ROOT, build_runner, capture, reads, route_input


def index(image,syms):
    if (syms['DispatchReturn'],syms['LookupDone'])!=(0x70,0xa3):
        raise ValueError('update probe PCs')
    p = syms['EventIndex']
    table = {}
    while image[p]:
        k = image[p],int.from_bytes(image[p+1:p+3],'little')
        table[k] = int.from_bytes(image[p+3:p+5],'little')
        p += 5
    if len(table)!=31:
        raise ValueError('unexpected table')
    return table


def verify(rows,table,open_frame=None):
    state = 0
    hits = misses = 0
    for r in rows:
        if r[2]==0x6e88:
            if state or r[7]!=0xdfff:
                raise ValueError('bad entry')
            entry = r
            state = 1
        elif state==1 and r[2]==0x70:
            want = table.get(entry[10:12])
            if (r[1],r[7],r[9])!=(0x30,0xdff1,16) or bool(r[3]&16)!=(want is not None) or (want and r[6]!=want):
                raise ValueError(f'{r[0]}: wrong lookup result')
            hits += int(want is not None)
            misses += int(want is None)
            state = 2
        elif state==2 and r[2]==0xa3:
            if (r[1]!=entry[1] or r[3:7]!=entry[3:7] or r[7:9]!=(0xdffd,0x6e8b)
                    or r[9:13]!=entry[9:13]):
                raise ValueError(f'{r[0]}: gateway state changed')
            state = 3
        elif r[2]==0x6e8b:
            if state!=3 or r[7]!=0xdfff:
                raise ValueError('missing or unbalanced return')
            state = 0
    if open_frame is not None and state==3 and entry[0]==open_frame:
        state = 0  # Locked automatic route ends inside the next, non-target event.
    if state or not hits or not misses:
        raise ValueError('incomplete route')
    return hits,misses


def differences(a,b):
    pcs = (0x6e88,0x16f0,0x1751,0x176e,0x6e8b)
    left,right = ([r for r in trace if r[2] in pcs] for trace in (a,b))
    drift = {}
    for x,y in zip(left,right,strict=True):
        if x[:13]+x[14:]!=y[:13]+y[14:]:
            drift.setdefault(hex(x[2]),[]).append((x[0],y[0]))
    return {pc:(len(v),v[0]) for pc,v in drift.items()}


def run(candidate,existing=None):
    builds = ('compact-control',candidate)
    paths = [ROOT/'roms/build'/k for k in builds]
    images = [(p/'prototype.gb').read_bytes() for p in paths]
    table = index(images[1],json.loads((paths[1]/'layout.json').read_bytes())['symbols'])
    if existing is None:
        runner,boots,_ = build_runner()
    failures = 0
    for model in ('dmg','sgb'):
        for name,route in json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes'].items():
            stream = route_input(route,model)
            dirs = [existing/f'{build}-{name}-{model}' if existing else
                    capture(runner,model,boots[model],rom,build+'-'+name,[len(stream)//2],stream)
                    for build,rom in zip(builds,images)]
            a,b = [list(reads(d)) for d in dirs]
            result = verify(b,table,route['frames'][model][-1] if name=='auto' else None)
            delta = differences(a,b)
            print(model,name,result,delta,flush=True)
            failures += bool(delta)
    if failures:
        raise SystemExit(f'{failures} failed routes')


if __name__=='__main__':
    run(sys.argv[1],Path(sys.argv[2]) if len(sys.argv)>2 else None)
