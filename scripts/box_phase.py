"""Compare selected windows at equal entry dots; no inferred safe CPU budget."""
from collections import Counter
from pathlib import Path
import json
import struct
import sys

from .box_compare import ROOT, box_key, boxes, reads


def same_line(gain):
    # Necessary only for matching the same absolute regular scanline.
    # Wall time includes interrupts and STAT waits.
    return gain-113,gain+113


def points(path,table):
    trace = list(reads(path))
    data = iter(boxes(list(struct.iter_unpack('<9I',(path/'boxes.bin').read_bytes()))))
    for i,r in enumerate(trace):
        if r[2]!=0x1a7b or r[8] not in (0x17fe,0x1a59):
            continue
        s,e,cost = next(data)
        k = box_key(r)
        if k not in table:
            continue
        if (r[0],r[7],r[8])!=(s[0],s[3],s[8]):
            raise ValueError('wrong entry')
        j = next(j for j in range(i+1,len(trace)) if trace[j][2]==0x1bbc)
        if trace[j][0]!=e[0] or trace[j][8]!=r[8]:
            raise ValueError('wrong return')
        path_rows = []
        draws = 0
        irq = None
        for t in trace[j+1:]:
            if t[2]==0x176e and len(path_rows)<3:
                draws += 1
            if t[2]==0x40 and len(path_rows)==3 and irq is None:
                irq = t[13]
            if t[2] in (0x1a7b,0x6e8b):
                raise ValueError(f'{k}: no wait')
            if t[2] in (0xd1a,0xd26,0xd28,0xd47):
                path_rows.append(t)
            if t[2]==0xd47:
                break
        if [t[2] for t in path_rows]!=[0xd1a,0xd26,0xd28,0xd47] or path_rows[0][8]!=path_rows[-1][8]:
            raise ValueError(f'{k}: unexpected wait path')
        phase = tuple(t[0]-s[0] for t in path_rows)
        if irq is None or draws!=int(k[0]=='clear'):
            raise ValueError(f'{k}: unexpected pre-wait drawing or IRQ')
        ly = path_rows[2][13]
        yield k,s[2],(e[0]-s[0])*70224+e[2],cost,phase,path_rows[0][8],s[0],ly,irq


def run(old,new):
    table = {(r['kind'],r['bank'],r['cursor']) for r in
             json.loads((ROOT/'data/preload-keys.json').read_bytes())['keys']}
    for model in ('dmg','sgb'):
        windows = {kind:[] for kind in ('early','open','clear')}
        for route in ('east','west','auto'):
            name = f'{route}-{model}'
            pairs = list(zip(points(old/name,table),points(new/name,table),strict=True))
            if len(pairs)!=(25 if route=='auto' else 42):
                raise ValueError('incomplete selection')
            gains,changes = [],[]
            for a,b in pairs:
                windows[a[0][0]].append(((144-a[7])%154,hex(a[0][2]),a[7],a[8]))
                if a[0]!=b[0] or a[5]!=b[5]:
                    raise ValueError('changed group or wait caller')
                if a[1]!=b[1]:
                    continue
                gains.append(((a[2]-b[2])//4,hex(a[0][2])))
                if a[4]!=b[4]:
                    changes.append((hex(a[0][2]),a[4],b[4]))
            print(name,len(gains),'equal entry dots:',min(gains),max(gains),
                  'changed waits',len(changes),changes[:1],
                  'return frame deltas',dict(Counter(b[3]-a[3] for _,a,b in changes)))
            if same_line(min(gains)[0])[1]>=same_line(max(gains)[0])[0]:
                raise ValueError('reassess common wall-time interval')
        print(model,'minimum nominal lines to LY144, cursor, publish LY, IRQ LY',
              {kind:min(v) for kind,v in windows.items()})


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
