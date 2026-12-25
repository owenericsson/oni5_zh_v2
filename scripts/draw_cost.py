"""Compare native column costs against the existing unrolled CopyPlanes body."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

from .event_keys import ROOT, build_runner, capture, route_input, compile_ticks, key


def capture_control(box=False):
    name = 'box-fill' if box else 'compact-control'
    image = (ROOT/'roms/build'/name/'prototype.gb').read_bytes()
    expected = ('8d1631d031228e8b4b713c7f26ad911e307c9bd68cd0f4a46a1416c117e5e216' if box else
                '5e62099e935c32c87141052d452da1121a7c97dd60ac29af1f095865e990e222')
    if sha256(image).hexdigest()!=expected:
        raise ValueError('wrong control build')
    os.environ['ONI_DRAW_COST'] = '1'
    runner,boots,_ = build_runner()
    for model,boot in boots.items():
        for label,route in json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes'].items():
            stream = route_input(route,model)
            capture(runner,model,boot,image,label,[len(stream)//2],stream)
    return runner.parent


def loads(lines):
    last = None
    for group,_,ticks in lines:
        if group.key!=last:
            seen = set()
            last = group.key
        for refs in ticks:
            fresh = set(refs)-seen
            seen.update(fresh)
            yield len(fresh)


def column(rows):
    start,end = rows[0],rows[-1]
    pcs = [r[1] for r in rows]
    irq = any(0x40<=pc<=0x60 for pc in pcs)
    path = [pc for pc in pcs if pc>0x60 and pc!=0x19f7]
    if path!=[0x176e,0x1803,0x19e5,0x19fe,0x19e5,0x19fe,0x1774] or start[3]!=end[3]:
        raise ValueError(f'{start[0]}: invalid native column')
    dots = (end[2]-start[2])%70224
    polls = pcs.count(0x19f7)-2
    writes = [i for i,pc in enumerate(pcs) if pc==0x19fe]
    if any(0x19f7 not in pcs[a:b] for a,b in zip([0,writes[0]+1],writes)) or dots%4 or end[0]-start[0] not in (0,1):
        raise ValueError('bad clock or STAT count')
    cycles = dots//4
    fixed = cycles-8*polls
    if not irq and fixed not in (267,276,279):
        raise ValueError(f'{start[0]}: unexpected cost {fixed}')
    return cycles,polls,irq


def measure(rows,plans,auto):
    result = Counter()
    active = pending = None
    low = 0xffff
    for row in rows:
        pc = row[1]
        if pc==0x6e88:
            if active is not None or row[3]!=0xdfff:
                raise ValueError('bad entry')
            active = row[5:7]
            plan = plans.get(active)
            pos = 0
        elif pc==0x6e8b:
            if pending or row[3]!=0xdfff or active is None:
                raise ValueError('bad exit')
            if plan is not None:
                if pos!=len(plan):
                    raise ValueError(f'{active}: missing columns {pos}/{len(plan)}')
                result['events'] += 1
                low = min(low,row[4])
            active = None
        elif active in plans:
            if pc==0x176e:
                if pending:
                    raise ValueError('nested column')
                pending = []
            pending.append(row)
            if pc==0x1774:
                cycles,polls,irq = column(pending)
                fresh = plan[pos]
                pos += 1
                pending = None
                result['columns'] += 1
                result['irq'] += irq
                result['polls'] += polls
                result['elapsed'] += cycles
                if not irq:
                    result['no_irq_over'] += 192*fresh>cycles
                    result['no_irq_min'] = min(result.get('no_irq_min',cycles),cycles)
                    result['no_irq_max'] = max(result['no_irq_max'],cycles)
                result['gate_copy_min'] += 125+192*fresh
                result['new'] += fresh
                # 16 x (ldh, and, untaken jr, read, store, inc e), no call or stalls.
                result['copy_min'] += 192*fresh
                result['over'] += 192*fresh>cycles
    if pending or (active is not None and (not auto or active in plans)):
        raise ValueError('truncated target')
    if result['events']!=(17 if auto else 31):
        raise ValueError('wrong coverage')
    return dict(result),hex(low)


def run(directory,original):
    plans = {}
    for r,lines in compile_ticks(original,ROOT/'local/m04/fusion12.zip'):
        bank,lo,hi = key(r)
        plans[bank,lo+256*hi] = list(loads(lines))
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            folder = directory/f'{route}-{model}'
            rows = struct.iter_unpack('<9I',(folder/'draw-cost.bin').read_bytes())
            print(folder.name,*measure(rows,plans,route=='auto'))


if __name__=='__main__':
    run(Path(sys.argv[2]) if len(sys.argv)>2 else capture_control(),Path(sys.argv[1]))
