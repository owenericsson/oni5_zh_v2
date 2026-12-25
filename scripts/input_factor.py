"""East route: compare shifted vs fixed replay within each image."""
import struct
import sys
from pathlib import Path
from itertools import groupby
from .phase_check import clock


def sample(p,m):
    dmg=m=='dmg'
    r,t=clock(p)
    anchor=0x3700 if dmg else 0x3742
    exits=[(x[11],x[0]) for x in r if x[2]==0x6e8b]
    start,=[f for c,f in exits if c==anchor]
    seq=[(x[2],x[11]) for x in r if x[2] in (0x18cb,0x6e8b) and x[0]<=start]
    groups=groupby((x for x in r if x[0]>=start and x[2]==0xd1a),lambda x:x[8])
    block,=[rows for pc,g in groups if pc==(0x6d83 if dmg else 0x7bc9) for rows in [list(g)] if rows[0][11]==(0x3714 if dmg else 0x376f)]
    if len(block)!=(60 if dmg else 32):raise ValueError(p)
    first,last=block[0][0],block[-1][0]
    reloads=[(f,d,v-256,pc) for f,d,k,v,pc,sp in struct.iter_unpack('<6I',(p/'state-bus.bin').read_bytes()) if k==0xff05 and f<=first]
    if reloads[-1][2:]!=(224,0x2d5c):raise ValueError('TIMA')
    n=16811+(92160 if dmg else 229376)
    data=(p/'frames.bin').read_bytes()
    if len(data)!=112*n+8196:raise ValueError('frame count')
    images=[data[i*n+16811:(i+1)*n] for i in range(111)]
    print(p.name,start,reloads[-1][:2],first,last,last-first+1-len(block))
    if not dmg:
        for f in (12351,12358):
            print('  SGB',f,'VBlank',sum(x[0]==f and x[2]==0x40 for x in r),
                  'prior wait',[(hex(x[8]),hex(x[11])) for x in r if x[0]==f-1 and x[2]==0xd1a])
    return seq,start,reloads[-1],images


def run(base,swap):
    for m in ('dmg','sgb'):
        a,b,c,d=[sample(Path(root)/(label+'-'+m),m) for root,label in [(base,'retail'),(swap,'retail-shift'),(swap,'cycle-fixed'),(base,'cycle')]]
        if not a[0]==b[0]==c[0]==d[0]:raise ValueError('event order')
        if c[1]-d[1]!=40:raise ValueError('fixed timing')
        print(m,'A/B unequal frames',sum(x!=y for x,y in zip(a[3],b[3])),'A/D',sum(x!=y for x,y in zip(a[3],d[3])))
        if a[1:]!=b[1:]:raise ValueError('retail shift changed baseline')

if __name__=='__main__':run(*sys.argv[1:])
