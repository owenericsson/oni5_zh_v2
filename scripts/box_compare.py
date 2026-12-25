"""Compare ordered map stores, box costs and event timing for the fill experiment."""
import json
from pathlib import Path
import struct
import sys

from .box_cost import ROOT, boxes, reads, compile_ticks, key, interval
from .preload_keys import box_key


def row_costs(rows):
    active = False
    for i,r in enumerate(rows):
        if r[1]==0x1a7b:
            active = r[8] in (0x17fe,0x1a59)
        if not active:
            continue
        if r[1]==0x1b3c:
            start,count = i,0
        elif r[1] in (0x1d46,0x1d8c):
            count += 1
            if count%20==0:
                yield interval(rows[start:i+1])
                start = i
        elif r[1]==0x1bbc:
            if count!=160:
                raise ValueError('incomplete frame')
            active = False


def compare(control,probe,table,targets):
    paths = (control,probe)
    raw = [list(struct.iter_unpack('<9I',(p/'boxes.bin').read_bytes())) for p in paths]
    stores = [[(r[1],*r[5:7]) for r in rows if r[1] in (0x1d46,0x1d8c)] for rows in raw]
    if stores[0]!=stores[1]:
        raise ValueError(f'{probe}: different stores')
    traces = [list(reads(p)) for p in paths]
    calls = [[r for r in rows if r[2]==0x1a7b] for rows in traces]
    if [r[7:12] for r in calls[0]]!=[r[7:12] for r in calls[1]]:
        raise ValueError('different box callers')
    chosen = [box_key(r) in table for r in calls[0] if r[8] in (0x17fe,0x1a59)]
    gains = [[],[]]
    for flag,(a,_,old),(b,_,new) in zip(chosen,boxes(raw[0]),boxes(raw[1]),strict=True):
        if a[8]!=b[8]:
            raise ValueError('changed box order')
        gains[flag].append(old-new)
    events = [[r for r in rows if r[2] in (0x6e88,0x6e8b)] for rows in traces]
    changed = [[],[]]
    for a,b in zip(*events,strict=True):
        if (a[2],a[10:12])!=(b[2],b[10:12]):
            raise ValueError('different event order')
        if a[2]==0x6e88:
            target = a[10:12] in targets
        if a[0]!=b[0]:
            changed[target].append((hex(a[2]),hex(a[11]),a[0],b[0]))
    rows = [a-b for a,b in zip(*map(row_costs,raw),strict=True)]
    print(probe.name,len(stores[0]),'stores; row gain',min(rows),max(rows),'other/selected gain M',
          [(len(g),min(g),max(g)) for g in gains],
          'other/target event frame differences',[(len(c),c[:1]) for c in changed])


def run(control,probe,original):
    table = {(r['kind'],r['bank'],r['cursor']) for r in
             json.loads((ROOT/'data/preload-keys.json').read_bytes())['keys']}
    targets = {(k[0],k[1]+256*k[2]) for r,_ in compile_ticks(original,ROOT/'local/m04/fusion12.zip')
               for k in [key(r)]}
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            name = f'{route}-{model}'
            compare(control/name,probe/name,table,targets)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
