"""Compare timer reloads and first observed accesses, including stack probes."""
import struct
from collections import Counter
from .phase_check import Path,clock,sys


def run(root,reference):
    for m,end,miss in [('dmg',11989,11917),('sgb',12441,12351)]:
        n=16811+(92160 if m=='dmg' else 229376)
        paths=[Path(root)/(s+'-'+m) for s in ('retail','cycle')]
        frames=[]
        for p in paths:
            data=(p/'frames.bin').read_bytes()
            if len(data)!=112*n+8196 or data[:111*n]!=(Path(reference)/p.name/'frames.bin').read_bytes()[:111*n]:raise ValueError('capture mismatch')
            frames.append(data[110*n+8619:110*n+16811])
        ds={0xc000+i for i,(a,b) in enumerate(zip(*frames)) if a!=b}
        phases=[]
        for p in paths:
            first={};timers=[];writers={}
            for f,d,k,v,pc,sp in struct.iter_unpack('<6I',(p/'state-bus.bin').read_bytes()):
                if 0xff04<=k<=0xff07 and f<miss:timers.append((f,d,k,v-256,pc))
                if k>>8==0xf4:k-=0x2000
                if k not in ds:continue
                if end<f<=end+200:first.setdefault(k,'W' if v>=256 else 'R')
                elif f<=end and v>=256:writers[k]=pc
            f,d,k,v,pc=timers[-1]
            if (k,v,pc)!=(0xff05,224,0x2d5c):raise ValueError(timers[-1])
            r,t=clock(p);tick=next(t[i] for i,x in enumerate(r) if x[2]==0x50 and x[0]==miss-2)
            phases.append(((f*70224+d)%32768,tick%32768))
            print(p.name,f,d,Counter((hex(k>>8),first.get(k,'-')) for k in ds),'D4 writers',sorted({hex(pc) for k,pc in writers.items() if k>>8==0xd4}))
        print(m,'reload/vector phase delta',[(b-a)%32768 for a,b in zip(*phases)])

if __name__=='__main__':run(*sys.argv[1:])
