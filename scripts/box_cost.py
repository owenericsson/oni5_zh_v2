"""Verify row-major box stores and match early opening to direct dialogue."""
from collections import Counter
import os
from pathlib import Path
import struct
import sys

from .group_preload import SAMPLE, capture_control, ROOT, compile_ticks, key, samples
from .line_cost import interval
from .prototype_trace import reads


def margin(native,failed_polls,patterns=6):
    """Scenario only: 128 M row setup/wrap, 10 M store, 12 M plane byte."""
    return native-8*128-160*10-patterns*192-8*failed_polls


def expected(base):
    if not 0x9800<=base<0x9c00:
        raise ValueError(f'unknown box position {base:x}')
    for y in range(8):
        left,inside,right = {0:(0xd0,0xd4,0xd1),7:(0xd2,0xd4,0xd3)}.get(y,(0xd5,0xcd,0xd5))
        for x,tile in enumerate([left]+[inside]*18+[right]):
            yield 0x9800+((base+32*y)&0x3e0)+((base+x)&31),tile


def boxes(rows):
    start = None
    for i,r in enumerate(rows):
        if r[1]==0x1a7b:
            if start is not None:
                raise ValueError('nested box')
            start = r
            first = end = None
        elif r[1]==0x1b3c:
            first = i
        elif r[1]==0x1bae:
            end = i
        elif r[1]==0x1bbc:
            if start is None or start[3]!=r[3] or start[8]!=r[8]:
                raise ValueError('box exit')
            if start[8] in (0x17fe,0x1a59):
                if first is None or end is None or first>=end:
                    raise ValueError('missing frame loop')
                part = rows[first:end+1]
                stores = [p[5:7] for p in part if p[1] in (0x1d46,0x1d8c)]
                if not stores or stores!=list(expected(stores[0][0])):
                    raise ValueError(f'{start[0]}: nonstandard frame writes')
                yield start,r,interval(part)
            start = None
    if start is not None:
        raise ValueError('incomplete box')


def analyze(folder,plans):
    data = list(boxes(list(struct.iter_unpack('<9I',(folder/'boxes.bin').read_bytes()))))
    trace = list(reads(folder))
    calls = [r for r in trace if r[2]==0x1a7b and r[8] in (0x17fe,0x1a59)]
    for (start,_,_),call in zip(data,calls,strict=True):
        if (start[0],start[3],start[8])!=(call[0],call[7],call[8]):
            raise ValueError('box trace mismatch')
    snapshots = SAMPLE.iter_unpack((folder/'slot-samples.bin').read_bytes())
    seen = set()
    for name,prev,entry,first,_,controls in samples(snapshots,plans):
        if entry[:3] in seen:
            continue
        seen.add(entry[:3])
        if controls or first[0]!=entry[0]:
            continue
        idx = max(i for i,(_,ret,_) in enumerate(data) if (ret[0],ret[2])<(entry[0],entry[2]))
        box,ret,cost = data[idx]
        call = calls[idx]
        if (box[8]!=0x1a59 or (prev and box[0]<=prev[0]) or call[10]!=entry[4]
                or not 0<entry[5]-call[11]<=6):
            raise ValueError(f'{name}: no prior open')
        before = [r for r in trace if r[2]==0x1a02 and r[0]<=box[0]][-1]
        if before[8]!=0x7842 or before[10:12]!=call[10:12]:
            raise ValueError(f'{name}: wrong caller')
        yield name,entry[0]-ret[0],entry[5]-call[11],cost


def run(directory,original):
    plans = {}
    for r,_ in compile_ticks(original,ROOT/'local/m04/fusion12.zip'):
        bank,lo,hi = key(r)
        plans[bank,lo+256*hi] = (r.key,)
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            folder = directory/f'{route}-{model}'
            early = list(analyze(folder,plans))
            if len(early)!=(4 if route=='auto' else 8):
                raise ValueError('early opening coverage')
            all_boxes = list(boxes(list(struct.iter_unpack('<9I',(folder/'boxes.bin').read_bytes()))))
            print(folder.name,'early',len(early),'frames',sorted(set(x[1] for x in early)),
                  'offsets',dict(Counter(x[2] for x in early)))
            for pc in (0x1a59,0x17fe):
                times = [cost for start,_,cost in all_boxes if start[8]==pc]
                print(hex(pc),len(times),min(times),max(times),'M',
                      'model: six tiles, 500 retries',margin(min(times),500))


if __name__=='__main__':
    os.environ.update(ONI_LINE_COST='1',ONI_SLOT_SAMPLES='1',ONI_BOX_COST='1')
    run(Path(sys.argv[2]) if len(sys.argv)>2 else capture_control(),Path(sys.argv[1]))
