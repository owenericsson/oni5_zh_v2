"""Replay the locked input routes; compare HRAM at dispatch to physical reads."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from .event_stream import key, compile_ticks
from .prototype_trace import ROOT, build_runner, inputs, reads
from .short_witness import capture


def route_input(route,model):
    case = json.loads((ROOT/'tests/route.json').read_bytes())
    steps = {}
    for name,actions in case['new'].items():
        steps[name] = actions
        if name == route['stop']:
            break
    else:
        raise ValueError('unknown route stop')
    for i,actions in enumerate(route[model].split('/')):
        steps[f'tail{i}'] = actions
    return inputs(steps,case['wait_before'].get(model,{}))[0]


def compare(trace,rows,keys):
    expected = []
    cursor = None
    for frame,bank,pc,_,af,bc,de,hl,sp in struct.iter_unpack('<9H',trace):
        if pc == 0x2030:
            cursor = ((bank&31)-1)*16384+hl
        if pc == 0x6e88:
            expected.append((frame,bank,sp,keys.get(cursor)))
    actual = (r for r in rows if r[2]==0x6e88)
    hits = []
    for (frame,bank,sp,want),r in zip(expected,actual,strict=True):
        k = bytes([r[10]])+r[11].to_bytes(2,'little')
        if (r[0],r[1],r[7])!=(frame,bank,sp) or (k if k in keys.values() else None)!=want:
            raise ValueError(f'frame {frame}: unexpected dispatch {k.hex()} vs {want}')
        if want:
            hits.append(k)
    return hits,len(expected)-len(hits)


def run(directory):
    lock = (ROOT/'data/ordinary-batch.json').read_bytes()
    if sha256(lock).hexdigest()!='dc75b7507d8065165accdbb870b12c697ba85b4494d6f3f7312d3a13ab94f3b0':
        raise ValueError('batch changed')
    keys = {r.start:key(r) for r,_ in compile_ticks(directory,ROOT/'local/m04/fusion12.zip')}
    runner,boots,rom = build_runner()
    for model,boot in boots.items():
        found = set()
        for label,route in json.loads(lock)['routes'].items():
            stream = route_input(route,model)
            folder = capture(runner,model,boot,rom,label,[len(stream)//2],stream)
            hits,miss = compare((directory/folder.name/'events.bin').read_bytes(),reads(folder),keys)
            found.update(hits)
            print(folder.name,len(hits),'hits',miss,'non-targets')
        if found!=set(keys.values()):
            raise ValueError(f'{model}: incomplete key coverage')


if __name__=='__main__':
    run(Path(sys.argv[1]))
