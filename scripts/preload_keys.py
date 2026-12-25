"""Prove box-key selection against native command reads and every observed box."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

from .event_timing import ROOT, compile_ticks, key, reads


def bridge(raw):
    # $61 consumes one parameter; only these straight-line command suffixes
    # have been checked. In particular $48 uses $6db0, not the $50..6f table.
    if (len(raw) not in (3,5,7) or raw[0]!=0x61 or raw[-1]!=0x57 or
            raw[1] not in (0,8,11,13,15) or
            raw[2:-1] not in (b'',b'\x48\x09',b'\x48\x09\xc4\x03',b'\x61\x0c')):
        raise ValueError('unverified command bridge')
    return raw[::2]


def box_key(row):
    if row[1]!=0x21 or row[2]!=0x1a7b:
        return None
    kind = {(0x1a59,0xdffb):'early',(0x1a59,0xdff9):'open',
            (0x17fe,0xdff9):'clear'}.get((row[8],row[7]))
    return (kind,*row[10:12]) if kind else None


def check_bridge(rows,i,j,native,rom):
    bank,cursor = rows[i][10:12]
    last = rows[j][11]
    offset = bank*16384+cursor-1
    if not 0<cursor<last<0x4000 or rows[j][10]!=bank:
        raise ValueError('cross-bank bridge')
    raw = rom[offset:bank*16384+last]
    commands = bridge(raw)
    begin = max(k for k in range(i) if rows[k][2]==0x6960)
    if [r[8] for r in rows[begin:i] if r[2]==0x1a02]!=[0x7842]:
        raise ValueError('unexpected speaker window caller')
    observed = [(x[10],x[11],x[3]>>8) for x in rows[begin:j] if x[2]==0x6960]
    if observed!=[(bank,cursor+2*k,v) for k,v in enumerate(commands)]:
        raise ValueError('different command path')
    start = (rows[begin][0],bank,cursor-1,0x61)
    pos, = [k for k,x in enumerate(native) if x==start]
    if native[pos+len(raw)-1][0]!=rows[j][0] or [(b,c,v) for _,b,c,v in native[pos:pos+len(raw)]]!=[
            (bank,cursor-1+k,v) for k,v in enumerate(raw)]:
        raise ValueError('different native parameter reads')


def verify(folder,source,plans,rom):
    rows = list(reads(folder))
    native = [(x[0],x[1]&31,x[7]-0x4000,x[5]>>8) for x in
              struct.iter_unpack('<9H',(source/'events.bin').read_bytes()) if x[2]==0x2031]
    boxes = {i:box_key(x) for i,x in enumerate(rows) if x[2]==0x1a7b}
    expected = {}
    current = None
    for i,x in enumerate(rows):
        if x[2]==0x6e88:
            current = plans.get(x[10:12])
            index = 0
            entry = i
        elif x[2]==0x176e and current:
            group,first,clear = current[index]
            index += 1
            if not first:
                continue
            pos = max(k for k in boxes if k<i)
            candidate = boxes[pos]
            if not candidate or pos in expected:
                raise ValueError(f'{group}: no unique box')
            bank,cursor = rows[entry][10:12]
            if clear is not None:
                required = ('clear',bank,clear)
            elif pos>entry:
                required = ('open',bank,cursor)
            else:
                check_bridge(rows,pos,entry,native,rom)
                required = ('early',bank,rows[pos][11])
            if candidate!=required:
                raise ValueError(f'{group}: {candidate} != {required}')
            expected[pos] = group
        elif x[2]==0x6e8b:
            if current and index!=len(current):
                raise ValueError('truncated event')
            current = None
    if current:
        raise ValueError('unfinished target')
    return [(k,expected.get(i)) for i,k in boxes.items()]


def build(observations):
    table = {}
    for k,g in observations:
        if g and (not k or table.setdefault(k,g)!=g):
            raise ValueError('ambiguous preload key')
    if any(table.get(k)!=g for k,g in observations):
        raise ValueError('non-target box alias')
    return table


def run(directory,original):
    rom = (ROOT/'roms/original/oni5_original.gb').read_bytes()
    plans = {}
    for r,lines in compile_ticks(original,ROOT/'local/m04/fusion12.zip'):
        bank,lo,hi = key(r)
        plan = []
        it = iter(lines)
        clear = None
        for clause in r.clauses:
            if clause.text:
                group,_,ticks = next(it)
                first = not plan or group.key!=plan[-1][0]
                plan.extend((group.key,first and j==0,clear) for j in range(len(ticks)))
            clear = clause.cursor%16384+1 if clause.action=='clear-reset' else None
        plans[bank,lo+256*hi] = plan
    routes = {}
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            name = f'{route}-{model}'
            obs = verify(directory/name,original/name,plans,rom)
            if sum(g is not None for _,g in obs)!=(25 if route=='auto' else 42):
                raise ValueError(f'{name}: missing groups')
            routes[name] = obs
    table = build(routes['east-dmg']+routes['west-dmg'])
    if len(table)!=42 or len(set(table.values()))!=42:
        raise ValueError('not one key per group')
    for name,obs in routes.items():
        if any(table.get(k)!=g for k,g in obs):
            raise ValueError(f'{name}: wrong preload')
        print(name,dict(Counter(k[0] if g else 'reject' for k,g in obs)))
    return table


def manifest(table):
    rom = (ROOT/'roms/original/oni5_original.gb').read_bytes()
    return dict(rom_sha256=hashlib.sha256(rom).hexdigest(),
                batch_sha256=hashlib.sha256((ROOT/'data/ordinary-batch.json').read_bytes()).hexdigest(),
                scope='compact-control / east,west,auto / dmg,sgb / observed box keys only',
                keys=[dict(group=g,kind=k,bank=b,cursor=c) for (k,b,c),g in sorted(table.items())])


if __name__=='__main__':
    if manifest(run(*map(Path,sys.argv[1:])))!=json.loads((ROOT/'data/preload-keys.json').read_bytes()):
        raise ValueError('preload evidence changed')
