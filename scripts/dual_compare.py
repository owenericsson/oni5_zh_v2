"""Stop the empty dual-entry replay at the first divergent checkpoint."""
import json
import os
from hashlib import sha256
from itertools import zip_longest

from .event_keys import ROOT, build_runner, capture, route_input
from .prototype_trace import reads, record


def checkpoints(path):
    for row in reads(path):
        if row[2] in (0xd1a,0xd47,0x6e88,0x6e8b,0x16f0,0x1751,0x176e,0x1a7b):
            yield row


def compare(control, trial):
    lines = pages = 0
    for i,(a,b) in enumerate(zip_longest(checkpoints(control),checkpoints(trial))):
        if not a or not b or a[:13]+a[14:] != b[:13]+b[14:]:
            print(trial.name, i, 'control/probe', a, b)
            return False
        lines += a[13] != b[13]
        pages += a[2] == 0xd1a and a[8] == 0x18c4
    if not pages:
        raise ValueError('missing page path')
    print(trial.name, pages, 'pages;',lines,'LY changes')
    return True


def run():
    image = (ROOT/'roms/build/dual-empty/prototype.gb').read_bytes()
    if sha256(image).hexdigest() != '0481241d4d522a733ef2fe1c4b1488bace2eeade0b4a64875b4a788dfe6ee839':
        raise ValueError('unknown dual build')
    os.environ['ONI_WAIT_PHASE']='1'
    runner, boots, _ = build_runner()
    routes = json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    for m in ('dmg','sgb'):
        for label in ('east','west','auto'):
            stream = route_input(routes[label],m)
            capture(runner,m,boots[m],image,label,[len(stream)//2],stream)
            name = f'{label}-{m}'
            if not compare(ROOT/'local/m04/witness-zk_ln9p7'/name, runner.parent/name):
                return False
    control = (ROOT/'roms/build/compact-control/prototype.gb').read_bytes()
    for m in ('dmg','sgb'):
        if not compare(record(runner,m,boots[m],control,'base'), record(runner,m,boots[m],image,'dual')):
            return False
    return True


if __name__ == '__main__':
    raise SystemExit(0 if run() else 1)
