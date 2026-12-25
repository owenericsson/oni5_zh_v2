"""Bound same-line transfers by native fetch + expansion + drawing time."""
from pathlib import Path
import os
import struct
import sys

from .draw_cost import ROOT, capture_control, compile_ticks, key, loads


def interval(rows):
    """Short, wait-free region; remove outermost IRQ including five M entry."""
    def delta(a,b):
        dots = (b[2]-a[2])%70224
        if dots%4 or b[0]-a[0] not in (0,1):
            raise ValueError('invalid active interval')
        return dots//4

    total = delta(rows[0],rows[-1])
    stack = []
    for r in rows:
        if r[1]==0xd1a:
            raise ValueError('wait inside active interval')
        if r[1] in (0x40,0x48,0x50,0x58,0x60):
            stack.append(r)
        if r[1]==0x10000:
            # A pending IRQ can vector before the next opcode after RETI.
            chained = r[7] in (0x40,0x48,0x50,0x58,0x60)
            if not stack or stack[-1][3]+(0 if chained else 2)!=r[3]:
                raise ValueError('bad interrupt return')
            entry = stack.pop()
            if not stack:
                total -= delta(entry,r)+5
    if stack or not 0<total<12000:
        raise ValueError('unclosed interrupt or invalid interval')
    return total


def budget(rows,plans):
    plan = start = None
    for i,r in enumerate(rows):
        pc = r[1]
        if pc==0x6e88:
            if plan:
                raise ValueError('nested dialogue')
            plan = plans.get(r[5:7])
            line = 0
            costs = []
            start = None
        elif plan:
            name,lines = plan
            if pc==0x174e and r[3]==0xdffb:
                if start is not None:
                    tail = interval(rows[start:i+1])
                    costs[-1] += tail
                start = i
            elif pc==0x1774:
                if start is None:
                    raise ValueError('missing start')
                costs.append(interval(rows[start:i+1]))
                start = None
            elif pc==0x1778:
                start = i
            elif pc==0x1751 and 0x7b<=r[8]>>8<=0x7f:
                if r[3]!=0xdffb or start is None or rows[start][1]!=0x174e:
                    raise ValueError('unexpected control')
                if costs:
                    needed = lines[line]
                    if len(costs)!=len(needed):
                        raise ValueError(f'{name}: incomplete line')
                    yield name,line+1,costs,needed
                    line += 1
                start = None
                costs = []
            elif pc==0x6e8b:
                if costs or line!=len(lines):
                    raise ValueError(f'{name}: truncated lines')
                plan = None
    if plan:
        raise ValueError('missing exit')


def run(directory,original):
    plans = {}
    for r,lines in compile_ticks(original,ROOT/'local/m04/fusion12.zip'):
        bank,lo,hi = key(r)
        fresh = iter(loads(lines))
        plans[bank,lo+256*hi] = r.key,[[192*next(fresh) for _ in ticks] for _,_,ticks in lines]
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            folder = directory/f'{route}-{model}'
            rows = list(struct.iter_unpack('<9I',(folder/'draw-cost.bin').read_bytes()))
            lines = list(budget(rows,plans))
            if sum(len(c) for _,_,c,_ in lines)!={'east':1044,'west':1034,'auto':688}[route]:
                raise ValueError('incomplete coverage')
            short = [(len(c),n,l,sum(c),sum(w)) for n,l,c,w in lines if sum(c)<sum(w)]
            late = [(len(c),n,l,c[0],w[0]) for n,l,c,w in lines if c[0]<w[0]]
            print(folder.name,len(lines),'active',sum(sum(c) for _,_,c,_ in lines),
                  'short',len(short),min(short,default=None),'first',len(late),min(late,default=None))


if __name__=='__main__':
    os.environ['ONI_LINE_COST']='1'
    run(Path(sys.argv[2]) if len(sys.argv)>2 else capture_control(),Path(sys.argv[1]))
