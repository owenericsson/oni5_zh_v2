"""Summarize the physical fetch timeline, never grant ownership from silence."""
import hashlib
import json
import mmap
from pathlib import Path
import re
import sys

from .tile_trace import ROOT, FRAME

POOL = frozenset(range(128, 184))  # base kana only, exclude marks, numbers, UI and blank
FONT = frozenset(range(128, 208))
SCENES = {'scroll': (1740, 2810), 'repeat': (15430, 16330), 'chain': (18220, 19920),
          'shop': (22000, 26540), 'choice': (30920, 32430)}


def ranges(numbers):
    result = []
    for n in sorted(numbers):
        if result and n == result[-1][1]+1:
            result[-1][1] = n
        else:
            result.append([n, n])
    return result


def addresses(slots):
    return ','.join(f'{0x8000+16*a:04X}' + (f'-{0x8000+16*b:04X}' if b>a else '')
                    for a,b in ranges(slots))


def row_slots(bits, y):
    mask = int.from_bytes(bits[y*32:y*32+32], 'little')
    return {i for i in FONT if mask >> i & 1} - {205}


def shop_fields(regs, maps):
    lcdc, sy, sx, _, _ = regs
    if lcdc != 0xc7 or sy%8 or sx%8:
        raise ValueError('shop is not on the checked signed BG grid')
    fields = []
    for y in (2,4,6,8,10,16):
        row = bytes(maps[((sy//8+y)%32)*32+(sx//8+x)%32] for x in range(20))
        for run in re.finditer(rb'[\x80-\xb7]+', row):
            width = len(run[0])
            # Two 12x12 cells share three columns. Keep partial end tiles.
            cells = width*8//12
            fields.append([y, run.start(), width, cells, 2*((12*cells+7)//8)])
    return fields


def sample(data, n):
    return FRAME.unpack_from(data, (n-1)*FRAME.size)


def scene(data, label, start, end):
    quiet, conflict, layers = [], set(), [set() for _ in range(4)]
    peak = {k:[-1,0] for k in ('all','font','pool')}
    roll = {}
    for n in range(start,end+1):
        flags, first, last, rows, act, regs, low, high, mode, maps = sample(data,n)
        if mode not in (0,1):
            raise ValueError(f'{label}@{n}: unexpected unsigned fetch')
        live = {i for i,v in enumerate(flags) if v&7}
        for bit,slots in enumerate(layers):
            slots.update(i for i,v in enumerate(flags) if v & (1<<bit))
        conflict.update(i for i in POOL if flags[i]&14)
        if not any(flags[i] for i in POOL):
            quiet.append(n)
        for key, members in [('all',live), ('font',live&FONT), ('pool',live&POOL)]:
            if len(members)>peak[key][0]:
                peak[key] = [len(members),n]
        if label == 'scroll':
            group = set()
            for y in range(18,28):
                slots = row_slots(rows,y)
                if not slots:
                    continue
                if not slots <= live or not low[y] <= high[y] < 144:
                    raise ValueError(f'row conflict @{n}:{y}')
                group.update(slots)
                row = roll.setdefault(y, [n,low[y],0,0])
                row[2:] = [n,high[y]]
            if len(group)>peak.get('lines',[-1])[0]:
                peak['lines'] = [len(group),n]
    if conflict:
        raise ValueError(f'{label}: reserved by OBJ/window/write: {addresses(conflict)}')
    result = dict(frames=[start,end], peaks=peak, quiet=ranges(quiet),
                  union=[len(s) for s in layers], touched=addresses(layers[0]&POOL),
                  writes=addresses(layers[3]))
    if label == 'scroll':
        if len(roll)!=10 or max(r[0] for r in roll.values())>min(r[2] for r in roll.values()):
            raise ValueError('missing five-row overlap')
        result['both'] = [max(r[0] for r in roll.values()),min(r[2] for r in roll.values())]
        result['rows'] = [roll[y] for y in range(18,28)]
        rows = sample(data,result['both'][0])[3]
        old = row_slots(rows,18)|row_slots(rows,19)
        new = set().union(*(row_slots(rows,y) for y in range(20,28)))
        result['old_new_shared'] = [len(old),len(new),len(old&new)]
    return result


def analyze(folder):
    anchors = json.loads((folder/'anchors.json').read_bytes())
    with (folder/'tiles.bin').open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        if len(data)!=FRAME.size*anchors['done'] or len(anchors)!=39:
            raise ValueError('truncated route')
        summary = {k:scene(data,k,*bounds) for k,bounds in SCENES.items()}
        summary['trace_sha256'] = hashlib.sha256(data).hexdigest()
        name = [n for n in range(18440,18495) if sample(data,n)[4][4]]
        rows = sample(data,18494)[3]
        speaker = row_slots(rows,13)|row_slots(rows,14)
        body = row_slots(rows,15)|row_slots(rows,16)
        if ([sample(data,n)[4][4] for n in name] != [1,2,4,8,16] or
                not any(sample(data,n)[4][7] for n in range(18463,18495)) or
                len(speaker)!=6 or not body):
            raise ValueError('missing name / body pair')
        summary['short'] = dict(name_reads=name, at=18494, name=addresses(speaker),
                                body=addresses(body), shared=addresses(speaker&body))
        for key in ('choose','buy'):
            flags,_,_,rows,_,regs,_,_,_,maps = sample(data,anchors[key])
            fields = shop_fields(regs,maps)
            need = sum(r[-1] for r in fields)
            summary['shop'][key] = dict(fields=fields, need=need, gap=max(0,need-len(POOL)),
                                        pool_live=sum(bool(flags[i]&7) for i in POOL))
        return summary


def report(folder):
    return {m:analyze(folder/m) for m in ('dmg','sgb')}


if __name__ == '__main__':
    observed = report(Path(sys.argv[1]))
    expected = json.loads((ROOT/'data/tile-lifetime.json').read_bytes())
    for model, result in observed.items():
        for key,value in result.items():
            if value != expected[model][key]:
                raise ValueError(f'{model}/{key}: lifetime drift')
    print('PASS DMG/SGB: 5 spans, name, shop fields and full trace hashes')
