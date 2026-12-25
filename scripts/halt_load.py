"""Bound visible-line OBJ selection from natural HALT snapshots."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import struct,sys
from .exit_cost import tails,events,START
from .clock_floor import floor


@lru_cache(maxsize=1024)
def density(lcdc,oam):
    lines=[0]*144
    if lcdc&2:
        for y in oam[::4]:
            for line in range(max(0,y-16),min(144,y-16+(16 if lcdc&4 else 8))):
                lines[line]=min(10,lines[line]+1)
    return tuple(lines)+(0,)*10


def collect(folder):
    spans={}
    for tail,reader in enumerate((events,tails)):
        for rows in reader(folder):
            a=None
            for t,pc,j,v in rows:
                if pc==START+2:a=t
                elif pc==START+3:
                    if a is None or a in spans:raise ValueError('alignment')
                    spans[a]=(tail,t-a);a=None
            if a is not None:spans[a]=(tail,None)
    for f,d,tail,regs,oam in struct.iter_unpack('<3I12s160s',(folder/'halt-load.bin').read_bytes()):
        t=f*70224+d
        kind,dots=spans.pop(t)
        if kind!=tail:raise ValueError('tail')
        if dots is None:continue
        lcdc,stat,scy,scx,ly,wy,wx,div,tima,tac,ie,flags=regs
        limit=floor(0xd3d|(div<<16),tima|(tac<<8)|(ly<<16)|(ie<<24))
        if limit>dots:raise ValueError(('clock',folder.name,t,limit,dots))
        lines=density(lcdc,oam)
        peak=max(lines[(ly+i)%154] for i in range(2+dots//456))
        window=bool(lcdc&32 and wx<=166 and wy<144)
        yield tail,lcdc,scx&7,window,peak,limit,flags&ie
    if spans:raise ValueError('missing HALTs')


def run(root):
    counts=Counter();modes=Counter();pending=Counter();scx=set()
    for m in ('dmg','sgb'):
        for r in ('east','west','auto'):
            for tail,lcdc,x,win,peak,limit,irq in collect(root/f'{r}-{m}'):
                counts[tail,peak]+=1;modes[tail,hex(lcdc),win]+=1;scx.add(x)
                if irq:pending[tail,irq]+=1
    print('OBJ upper bounds',counts,'LCDC/window',modes,'SCX low',sorted(scx),'pending',pending)


if __name__=='__main__':run(Path(sys.argv[1]))
