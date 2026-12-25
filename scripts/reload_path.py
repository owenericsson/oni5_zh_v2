"""Reconcile east phase deltas with TIMA and independent transfer markers."""
import struct
import sys
from pathlib import Path
from .phase_check import clock

ANCHORS=((0x6e8b,0x36eb),(0x1bae,0x36f0),(0x7abe,0x36f0),(0x176e,0x475),(0x1771,0x475),(0x1882,0x3700),(0x6e8b,0x3700))


def path(p):
    r,t=clock(p);ticks=[];keys=[]
    for pc,c in ANCHORS:
        i,=[i for i,x in enumerate(r) if (x[2],x[11])==(pc,c) and 11600<x[0]<11926]
        ticks.append(t[i]);keys.append((r[i][1],r[i][7:9]))
    if any(a>=b for a,b in zip(ticks,ticks[1:])):raise ValueError('order')
    return ticks,keys


def run(root,full):
    for m in ('dmg','sgb'):
        paths=[Path(root)/(s+'-'+m) for s in ('retail','cycle')];p=Path(full)/('east-'+m)
        (a,ka),(b,kb),(ref,kr)=map(path,paths+[p])
        if not ka==kb==kr or b!=ref:raise ValueError('anchor mismatch')
        for ts,q in zip((a,b),paths):
            ts.append(next(f*70224+d for f,d,k,v,pc,_ in struct.iter_unpack('<6I',(q/'state-bus.bin').read_bytes()) if k==0xff05 and pc==0x2d5c and v==480 and f*70224+d>ts[-1]))
        def markers(file,fmt):
            return [f*70224+d for f,d,*_ in struct.iter_unpack(fmt,(p/file).read_bytes()) if b[0]<f*70224+d<b[-1]]
        x,y,z,w=markers('cycle.bin','<7I2048s');prev,l,h,end=markers('probe.bin','<8I896s')
        if not (prev==y and end==w and x<y<b[2] and b[3]<l<h<b[4] and b[5]<z<w<b[6]):raise ValueError('markers')
        gaps=[v-u for u,v in zip(a,b)]
        print(m,'delta dots',[v-u for u,v in zip(gaps,gaps[1:])],'total',gaps[-1],'gross windows',y-x,h-l,w-z)

if __name__=='__main__':run(*sys.argv[1:])
