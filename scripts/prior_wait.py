"""Check sampled pre-draw wait keys and conservative slot pressure."""
import json
from pathlib import Path
import struct
import sys

from .dialogue_tiles import prepare, ROOT
from .preload_keys import reads, box_key

MAP = struct.Struct('<4I2048s160s')
SLOTS = set(range(128,184))


def unused(state):
    lcd,tiles,oam = state[3:]
    used = set(tiles)
    for tile in oam[2::4]:
        if lcd&4:
            used.update((tile&254,tile|1))
        else:
            used.add(tile)
    return SLOTS-used


def wait_key(r):
    return r[1],r[7],r[8],r[10],r[11]


def guard_counts(keys,observed):
    """Count false admissions before a hypothetical switch to the stream bank."""
    masks = (lambda k:k[2]&255, lambda k:k[:3], lambda k:k[:4])
    accepted = [{f(k) for k in keys} for f in masks]
    counts = [0]*len(masks)
    for k in observed:
        if k not in keys:
            for i,f in enumerate(masks):
                counts[i] += f(k) in accepted[i]
    return counts


def scan(path,table,*,original=False):
    # Original four-iteration loop vs. gateway's final unrolled wait.
    caller=0x7ac3 if original else 0x7ac4
    maps = iter(MAP.iter_unpack((path/'wait-maps.bin').read_bytes()))
    waits,chosen = {},{}
    entry = pending = opening = None
    for i,r in enumerate(reads(path)):
        pc = r[2]
        if pc==0xd1a:
            entry = i,wait_key(r)
            last_iteration = not original or r[4]>>8==1
        if pc not in (0xd28,0x1a7b,0x176e):
            continue
        state = next(maps)
        if state[:2]!=(r[0],pc):
            raise ValueError('unaligned maps')
        if pc==0xd28:
            idx,key = entry
            waits[idx] = key
            free = unused(state)
            ly = r[13]
            if pending:
                pending[3].intersection_update(free)
            if opening and key[2]==caller and last_iteration:
                if key!=opening[0] or pending:
                    raise ValueError('wrong opening wait')
                pending = idx,opening[1],ly,free.copy()
                opening = None
            entry = None
            continue
        if pc==0x1a7b:
            if waits:
                free &= unused(state)
            if pending:
                pending[3].intersection_update(unused(state))
            k = box_key(r)
            if k in table and k[0]!='clear':
                if opening or pending:
                    raise ValueError('overlapping opening')
                opening = (0x22,0xdfed if k[0]=='early' else 0xdfeb,caller,*k[1:]),table[k]
            elif k in table:
                name = table[k]
                first = name.endswith(':0')
                if key[:3]!=((0x22,0xdfeb,caller) if first else (0x21,0xdff3,0x18c4)):
                    raise ValueError((name,key))
                if key[3]!=k[1] or (not first and key[4]+1!=k[2]):
                    raise ValueError('wrong page')
                if pending or idx in chosen:
                    raise ValueError('shared pre-clear wait')
                pending = idx,name,ly,free.copy()
        elif pending:
            j,name,line,available = pending
            if j!=idx and waits[j][1]!=0xdfed:
                raise ValueError('wait before draw')
            chosen[j] = name,line,available & unused(state)
            pending = None
    if opening or pending or next(maps,None) is not None:
        raise ValueError('incomplete wait trace')
    return waits,chosen


def run(directory,batch):
    table = {(r['kind'],r['bank'],r['cursor']):r['group'] for r in
             json.loads((ROOT/'data/preload-keys.json').read_bytes())['keys']}
    groups = {g.key:g.patterns for g in prepare(batch,ROOT/'local/m04/fusion12.zip')[2]}
    lookup = {}
    evidence = []
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            path = directory/f'{route}-{model}'
            waits,chosen = scan(path,table)
            if len(chosen)!=(25 if route=='auto' else 42):
                raise ValueError('missing wait')
            if model=='dmg' and route!='auto':
                for i,(name,_,_) in chosen.items():
                    if lookup.setdefault(waits[i],name)!=name:
                        raise ValueError('ambiguous wait key')
            evidence.append((path.name,waits,chosen))
    if len(lookup)!=42:
        raise ValueError('incomplete key set')
    common = {name:SLOTS.copy() for name in groups}
    for route,waits,chosen in evidence:
        for name,_,slots in chosen.values():
            common[name] &= slots
        hits = {i:lookup[k] for i,k in waits.items() if k in lookup}
        if hits!={i:v[0] for i,v in chosen.items()}:
            raise ValueError((route,list(set(hits.items())^set((i,v[0]) for i,v in chosen.items()))[:3]))
        for first in (True,False):
            items = [(name,(144-ly)%154,len(slots),len(groups[name]))
                     for name,ly,slots in chosen.values() if name.endswith(':0')==first]
            print(route,'open' if first else 'page',len(items),'min nominal lines',
                  min((l,n) for n,l,_,_ in items),'min sampled slots',min(x[2] for x in items),
                  'whole group exceeds samples',sum(s<p for _,_,s,p in items))
    print('other waits',sum(len(w)-len(c) for _,w,c in evidence))
    print('false admissions (caller low, bank/SP/caller, plus text bank)',
          guard_counts(lookup,(k for _,w,_ in evidence for k in w.values())))
    print('common sampled slots',sorted(set.intersection(*common.values())))
    for name,patterns in groups.items():
        prefix,seq = name.rsplit(':',1)
        if int(seq):
            prior = groups[f'{prefix}:{int(seq)-1}']
            if len(set(prior)|set(patterns[:6]))>56:
                raise ValueError('prefix overflow: '+name)
    source = json.loads((ROOT/'data/preload-keys.json').read_bytes())
    return dict(rom_sha256=source['rom_sha256'],batch_sha256=source['batch_sha256'],
                scope='observed pre-draw waits only; no ownership guarantee',
                keys=[dict(group=name,bank=k[0],sp=k[1],caller=k[2],text_bank=k[3],cursor=k[4],
                           sampled_unused_mask=hex(sum(1<<(s-128) for s in common[name])))
                      for k,name in sorted(lookup.items())])


if __name__=='__main__':
    if run(*map(Path,sys.argv[1:]))!=json.loads((ROOT/'data/wait-keys.json').read_bytes()):
        raise ValueError('wait evidence changed')
