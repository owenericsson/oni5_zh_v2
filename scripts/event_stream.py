"""Offline RGBDS resource link. Does not patch a ROM or grant any VRAM slots."""
from pathlib import Path
import sys
import tempfile

from .dialogue_ticks import compile_ticks, ROOT
from .prototype_build import link, SIZE
from .prototype_resources import db


def key(r):
    bank, cursor = divmod(r.start, 0x4000)
    if not 1 <= bank < 16 or not r.start+1 < r.resume <= (bank+1)*0x4000:
        raise ValueError(f'{r.key}: invalid event bank')
    return bytes([bank])+(cursor+1).to_bytes(2,'little')


def offsets(events):
    if not 1 <= len(events) <= 51:
        raise ValueError('invalid direct index size')
    empty = 5*len(events)
    result = bytearray([empty]*256)
    for i,(r,_) in enumerate(events):
        _,lo,hi = key(r)
        bucket = (lo-hi)&255
        if result[bucket]!=empty:
            raise ValueError(f'{r.key}: direct index collision')
        result[bucket] = 5*i
    return bytes(result)


def encode(events,group_labels=False):
    index, streams, pool = {}, [], {}
    for r, lines in events:
        k = key(r)
        if k in index:
            raise ValueError(f'{r.key}: duplicate cursor')
        label = f'Stream{len(index)}'
        index[k] = [db(k), f'dw {label}']
        streams.append(label+'::')
        last = None
        for group, y, ticks in lines:
            new = group.key != last
            if new:
                slots = {}
                if group_labels:streams.append('Group_'+group.key.replace('-','_').replace(':','_')+'::')
            last = group.key
            for i, refs in enumerate(ticks):
                # 0 = no draw. Bits 7/6 mark group/line start, low bits are slot count.
                data = bytearray([len(refs) | (64 if not i else 0) | (128 if new and not i else 0)])
                if getattr(refs,'extra',False):data[0]|=32
                for j,ref in enumerate(refs):
                    tile = group.patterns[ref]
                    if len(tile) != 16 or tile[::2] != tile[1::2]:
                        raise ValueError(f'{r.key}: unequal planes')
                    if ref not in slots:
                        slots[ref] = len(slots)
                        offset = pool.setdefault(tile[::2],len(pool)*8)
                        if offset>=0x4000:raise ValueError(group.key)
                        data.extend((offset | (0xc000 if j in getattr(refs,'mask',()) else 0x8000)).to_bytes(2,'big'))
                    else:
                        data.append(slots[ref])
                streams.append(db(data))
        streams.append('db 255')
    source = [s for row in index.values() for s in row]+['db 0']+streams+['PlanePool::']
    return '\n'.join(source+[db(p) for p in pool])+'\n'


def verify(bank, base, pool, events):
    index = {}
    for r,_ in events:
        k = bank[base:base+3]
        if k != key(r) or k in index:
            raise ValueError(f'{r.key}: bad index')
        index[k] = int.from_bytes(bank[base+3:base+5],'little')-0x4000
        base += 5
    if bank[base] != 0 or len(bank)>16384:
        raise ValueError('bad sentinel or bank overflow')
    pos = base+1
    for r, lines in events:
        if index[key(r)] != pos:
            raise ValueError(f'{r.key}: bad pointer')
        last = None
        for group, y, ticks in lines:
            for i, refs in enumerate(ticks):
                header = bank[pos]
                pos += 1
                if (header&63 != len(refs)+32*getattr(refs,'extra',False) or bool(header&64) != (i==0)
                        or bool(header&128) != (last != group.key)):
                    raise ValueError(f'{r.key}: tick mismatch')
                if header&128:
                    slots = []
                    last = group.key
                for j,ref in enumerate(refs):
                    slot = bank[pos]
                    pos += 1
                    if (slot>=192)!=(j in getattr(refs,'mask',())):raise ValueError(group.key)
                    if slot&128:
                        addr = pool+((slot&63)<<8)+bank[pos]
                        pos += 1
                        if (addr-pool)%8 or addr+8>len(bank) or len(slots)>=56:
                            raise ValueError(f'{r.key}: invalid plane')
                        slot = len(slots)
                        slots.append(bytes(v for v in bank[addr:addr+8] for _ in range(2)))
                    if slot>=len(slots) or slots[slot]!=group.patterns[ref]:
                        raise ValueError(f'{r.key}: wrong tile')
        if bank[pos]!=255:
            raise ValueError(f'{r.key}: missing terminator')
        pos += 1
    if pos != pool:
        raise ValueError('stream overlap')


def offline(events):
    with tempfile.TemporaryDirectory(dir=ROOT/'local') as name:
        work = Path(name)
        (work/'events.inc').write_text(encode(events))
        linked, symbols = link(work,'event_stream.asm')
    bank = linked[SIZE:symbols['EventEnd']]
    verify(bank,symbols['EventIndex']-SIZE,symbols['PlanePool']-SIZE,events)
    return bank


if __name__ == '__main__':
    events = list(compile_ticks(*map(Path,sys.argv[1:])))
    bank = offline(events)
    print(len(events),'entries;',len(bank),'bytes;',16384-len(bank),'free before sample')
