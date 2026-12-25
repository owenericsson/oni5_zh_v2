"""Replay compact-control with ONI_DISPATCH_STACK (Dispatch AF/BC slots hold stack words)."""
from collections import Counter
from hashlib import sha256
import os
import sys
from pathlib import Path

from .prototype_trace import ROOT, build_runner, record, reads


def check(path, model):
    calls = Counter()
    pending = None
    count = 0
    gateway = None
    for row in reads(path):
        if row[2] == 0x61:
            gateway = row
        elif row[2] == 0x4000 and row[1] == 0x30:
            if (gateway is None or row[8] != 0x70 or row[7]+12 != gateway[7]
                    or row[3] != gateway[8] or row[10:12] != gateway[10:12]):
                raise ValueError((model, row[0], 'Dispatch stack or text'))
            count += 1
            if row[3] == 0x8b:
                if pending is not None:
                    raise ValueError('overlapping transfers')
                pending = gateway, row[4]
            gateway = None
        elif row[2] == 0xd1a and pending:
            entry, caller = pending
            if (entry[7]+2 != row[7] or row[8] != caller or entry[1] != row[1]
                    or entry[3:7] != row[3:7] or entry[9:12] != row[9:12]):
                raise ValueError((model, row[0], 'transfer restore'))
            calls[caller] += 1
            pending = None
    if pending or count != {'dmg':665,'sgb':695}[model] or calls != {0x7ac1:96,0x1be8:2,0x6323:1}:
        raise ValueError((model, count, calls))
    print(model, count, {hex(k):v for k,v in calls.items()})


if __name__ == '__main__':
    if len(sys.argv) == 2:
        for model in ('dmg', 'sgb'):
            check(Path(sys.argv[1])/('gateway-'+model), model)
    else:
        rom = (ROOT/'roms/build/compact-control/prototype.gb').read_bytes()
        if sha256(rom).hexdigest() != '5e62099e935c32c87141052d452da1121a7c97dd60ac29af1f095865e990e222':
            raise ValueError('control changed')
        os.environ['ONI_DISPATCH_STACK'] = '1'
        runner, boots, _ = build_runner()
        for model in ('dmg', 'sgb'):
            check(record(runner, model, boots[model], rom, 'gateway'), model)
