"""Join group deadlines to conservative map and sprite reference snapshots."""
from collections import Counter
from itertools import groupby
import os
from pathlib import Path
import struct
import sys

from .line_cost import ROOT, budget, capture_control, compile_ticks, key, loads
from .tile_plan import candidate_slots

SAMPLE = struct.Struct('<7I2048s160s896s')
POOL = frozenset((a-0x8000)//16 for a in candidate_slots())


def references(sample):
    lcd, maps, oam = sample[6:9]
    sprites = set(oam[2::4])
    if lcd&4:
        sprites |= {v^1 for v in sprites}
    return POOL & (set(maps)|sprites)


def deficit(costs,needed):
    # Even granting every active cycle to CopyPlanes, each prefix must fit.
    balance = peak = 0
    for cost,transfer in zip(costs,needed,strict=True):
        balance += transfer-cost
        peak = max(peak,balance)
    return (peak+191)//192


def samples(rows,plans):
    previous = active = None
    for s in rows:
        if s[1]==0x6e88:
            if active is not None:
                raise ValueError('nested event')
            active = s[4:6]
            entry = s
            controls = []
            start = None
            draws = []
        elif s[1]==0x6e8b:
            previous = s
            active = None
        elif active in plans:
            if s[1]==0x174e and start is None:
                start = s
            if s[1]==0x1774:
                draws.append(s)
            if s[1]==0x1751 and 0x7b<=s[3]<=0x7f:
                if draws:
                    if start is None:
                        raise ValueError('missing fetch')
                    yield plans[active][0],previous,entry,start,draws,tuple(controls)
                    controls = []
                controls.append(s[3])
                start = None
                draws = []


def analyze(folder,plans,groups):
    raw = (folder/'draw-cost.bin').read_bytes()
    lines = budget(list(struct.iter_unpack('<9I',raw)),plans)
    snapshots = SAMPLE.iter_unpack((folder/'slot-samples.bin').read_bytes())
    joined = zip(lines,samples(snapshots,plans),strict=True)
    last_draw = None
    for (_,group_id),chunk in groupby(joined,lambda x:(x[1][2][:3],groups[x[0][0],x[0][1]].key)):
        costs,needed = [],[]
        for (name,line,c,w),(observed,prev,entry,start,draws,commands) in chunk:
            if name!=observed or len(draws)!=len(c):
                raise ValueError(f'{name}: mismatched traces')
            if not costs:
                first = start
                opening = line==1
                group = groups[name,line]
                first_draw = draws[0]
                prefix = commands
            costs.extend(c)
            needed.extend(w)
        if sum(needed)!=192*len(group.patterns):
            raise ValueError(f'{group_id}: incomplete group')
        origin = entry if opening else last_draw
        last_draw = draws[-1]
        refs = references(first)
        initial = references(origin)
        lead = deficit(costs,needed)
        yield dict(group=group_id,opening=opening,lead=lead,first_need=needed[0]//192,
                   gap=first[0]-origin[0],fetch=first[0],draw=first_draw[0],prefix=prefix,
                   prior=prev[4:6] if prev else None,prior_gap=entry[0]-prev[0] if prev else None,
                   refs=len(refs),unchanged=origin[9]==first[9],initial=len(initial),
                   tight=len(refs)+len(group.patterns)>len(POOL),
                   conflict=bool((initial|refs) & set(sorted(POOL)[:lead])))


def run(directory,original):
    plans,groups = {},{}
    for r,lines in compile_ticks(original,ROOT/'local/m04/fusion12.zip'):
        b,lo,hi = key(r)
        fresh = iter(loads(lines))
        plans[b,lo+256*hi] = r.key,[[192*next(fresh) for _ in ticks] for _,_,ticks in lines]
        for i,(g,_,_) in enumerate(lines,1):
            groups[r.key,i] = g
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            folder = directory/f'{route}-{model}'
            result = list(analyze(folder,plans,groups))
            if sum(s['opening'] for s in result)!=(17 if route=='auto' else 31):
                raise ValueError('missing event')
            for flag in (True,False):
                batch = [s for s in result if s['opening']==flag]
                print(folder.name,'first' if flag else 'next',len(batch),
                      'lead',dict(Counter(s['lead'] for s in batch)),
                      'window',dict(Counter(s['gap'] for s in batch)),
                      {k:sum(bool(s[k]) for s in batch) for k in ('refs','tight','conflict')},
                      'prefix',dict(Counter(s['prefix'] for s in batch)),
                      'back-to-back',sum(s['prior_gap']==0 for s in batch) if flag else '-')


if __name__=='__main__':
    os.environ.update(ONI_LINE_COST='1',ONI_SLOT_SAMPLES='1')
    run(Path(sys.argv[2]) if len(sys.argv)>2 else capture_control(),Path(sys.argv[1]))
