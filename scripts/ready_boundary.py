"""Correlate physical slot release and IME with the actual keyed gateway."""
import json
import sys
from collections import Counter
from pathlib import Path

from .handoff import ROOT, windows
from .keyed_check import reads
from .live_slots import compile_plans


def inspect(root, eligible=None):
    keys = json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    pc = json.loads((ROOT/'roms/build/keyed-abi/layout.json').read_bytes())['symbols']['WaitResult'] - 0x3c000
    needs = compile_plans()[1]
    counts, focus = Counter(), {}
    for path in sorted(root.glob('*/handoff.bin')):
        folder = path.parent
        hits = (r for r in reads(folder) if r[1] == 48 and r[2] == pc and r[3] >> 8)
        for hit, (name, start, first, free) in zip(hits, windows(folder, keys), strict=True):
            if keys[(hit[3] >> 8)-1]['group'] != name or (hit[12], hit[9]) != (1, 16):
                raise ValueError((folder.name, name, 'gateway mismatch'))
            early = sum(t == start for t in free.values())
            if eligible is not None and early != 56:
                eligible.discard(name)
            counts[early >= needs[name], len(free) >= needs[name]] += 1
            if name == 'EV-57-ROM1342C:0':
                if folder.name in focus:
                    raise ValueError('duplicate focus')
                focus[folder.name] = (needs[name], early, first-start)
    expected = {f'{route}-{model}' for route in ('east','west','auto') for model in ('dmg','sgb')}
    if set(focus) != expected or counts.total() != 218:
        raise ValueError('incomplete baseline')
    return counts, Counter(focus.values())


def column_table(root, keys,cycle=False,counts=None):
    inspect(root)
    needs=compile_plans()[1] if counts is None else counts
    slots={}
    for f in root.glob('*/handoff.bin'):
        for name,_,_,free in windows(f.parent,keys):
            slots.setdefault(name,set(free)).intersection_update(free)
    lines=[];ends=[]
    for row in keys:
        name=row['group']
        holes=set(range(128,184))-slots[name]
        if holes not in (set(),{0x98,0xb2}) or not 0<needs[name]<=len(slots[name]):
            raise ValueError(('unsupported allocation',name))
        lines.append('    dw Group_'+name.replace('-','_').replace(':','_')+(' + $8000' if holes else ''))
        ends.append(sorted(slots[name])[needs[name]-1]+1)
    if cycle:lines.extend(['RestoreEnds:', '    db '+','.join(map(str,ends))])
    return '\n'.join(lines)+'\n'


def probe_table(root, keys, events):
    streams = {lines[0][0].key: i for i, (_, lines) in enumerate(events)}
    eligible = set(streams)
    inspect(root, eligible)
    if len(eligible) != 16:
        raise ValueError('unexpected probe scope')
    return '\n'.join('    dw Stream%d' % streams[k['group']] if k['group'] in eligible
                     else '    dw 0' for k in keys) + '\n'


if __name__ == '__main__':
    print(*inspect(Path(sys.argv[1])))
