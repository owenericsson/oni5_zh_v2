"""Compare candidate entry coverage on the compact-control six-route witness."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from .prior_wait import ROOT, reads, scan


def audit(path, table, keys):
    waits, selected = scan(path, table)
    counts = Counter()
    previous = active = None
    gateway = opening = None
    for i, row in enumerate(reads(path)):
        if row[2] == 0x61 and row[8] == 0x8b:
            if gateway is not None or opening is not None:
                raise ValueError((path.name, i, 'overlapping transfer'))
            gateway = row
        if row[2] == 0xd1a:
            if active is not None:
                raise ValueError((path.name, i, 'nested wait'))
            key = waits[i]
            group = keys.get(key)
            if group != (selected[i][0] if i in selected else None):
                raise ValueError((path.name, i, 'key disagreement'))
            site = key[2]
            if gateway is not None:
                if (site != 0x7ac1 or row[7] != gateway[7]+2 or
                        row[1:2]+row[3:7]+row[9:12] != gateway[1:2]+gateway[3:7]+gateway[9:12]):
                    raise ValueError((path.name, i, 'transfer context mismatch'))
                opening, gateway = gateway, None
            elif site == 0x7ac1:
                raise ValueError((path.name, i, 'missing transfer'))
            elif opening is not None:
                if site != 0x7ac4 or row[7] != opening[7]+2 or row[1] != opening[1]:
                    raise ValueError((path.name, i, 'wrong opening stack'))
                counts['paired'] += 1
                opening = None
            if site in (0x1be8, 0x6323):
                counts['shared wait'] += 1
            if site == 0x7ac4:
                if not previous or previous[2] != 0x7ac1 or previous[3:] != key[3:]:
                    raise ValueError((path.name, i, 'opening context changed'))
            if site in (0x7ac4, 0x18c4):
                if key[0] != (0x22 if site == 0x7ac4 else 0x21):
                    raise ValueError((path.name, i, 'bank mismatch'))
                counts[site, bool(group)] += 1
                counts['near'] += row[13] in (142, 143)
            elif group:
                raise ValueError((path.name, i, 'missed target'))
            previous = key
            active = row
        elif row[2] == 0xd47:
            if active is None or row[7:9] != active[7:9]:
                raise ValueError((path.name, i, 'return mismatch'))
            counts['returned'] += 1
            active = None
    if gateway is not None or opening is not None:
        raise ValueError((path.name, 'truncated transfer'))
    if active is not None:
        if active[8] != 0x612b or active[0] != row[0]:
            raise ValueError((path.name, 'unpaired wait'))
        counts['cut'] += 1
    return counts


def run(directory):
    rom = (ROOT/'roms/build/compact-control/prototype.gb').read_bytes()
    if sha256(rom).hexdigest() != '5e62099e935c32c87141052d452da1121a7c97dd60ac29af1f095865e990e222':
        raise ValueError('control changed')
    if rom[0x18c1:0x18c4] != bytes.fromhex('cd1a0d') or rom[0x88:0x8e] != bytes.fromhex('cd6100c31a0d'):
        raise ValueError('unexpected page call or transfer tail')
    table = {(r['kind'],r['bank'],r['cursor']):r['group'] for r in
             json.loads((ROOT/'data/preload-keys.json').read_bytes())['keys']}
    keys = {(r['bank'],r['sp'],r['caller'],r['text_bank'],r['cursor']):r['group']
            for r in json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']}
    total = Counter()
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            total.update(audit(directory/f'{route}-{model}', table, keys))
    print(total)
    if len(keys) != 42 or total != Counter({(0x7ac4,True):158,(0x7ac4,False):244,
            (0x18c4,True):60,(0x18c4,False):190,'returned':31032,'cut':4,
            'paired':402, 'shared wait':106}):
        raise ValueError('route baseline changed')


if __name__ == '__main__':
    run(Path(sys.argv[1]))
