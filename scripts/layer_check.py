"""Contrast normal, no-OBJ and no-BG replay without changing guest state."""
from collections import Counter
from .phase_check import clock,Path,sys


def read(path,size):
    data=(path/'frames.bin').read_bytes()
    if len(data)!=111*size+8196:raise ValueError('frame size')
    return [data[i*size:(i+1)*size] for i in range(111)]


def run(normal,no_obj,no_bg):
    for m,f,i,j in [('dmg',11889,11952,11956),('sgb',12341,12383,12385)]:
        size=16811+(92160 if m=='dmg' else 229376)
        ends=[];timers=[];pairs=[]
        for label,k in [('retail',i),('cycle',j)]:
            paths=[Path(d)/(label+'-'+m) for d in (normal,no_obj,no_bg)]
            r,t=clock(paths[0]);timers.append([t[z] for z,x in enumerate(r) if x[2]==0x50])
            base=read(paths[0],size);ends.append((base[-1],r[-1][11]));frames=[base]
            for p in paths[1:]:
                v=read(p,size)
                if clock(p)!=(r,t) or any(a[:16811]!=b[:16811] for a,b in zip(base,v)):raise ValueError(('guest state',p))
                frames.append(v)
            pairs.append([v[k-f+10][16811:] for v in frames])
        counts=[sum(x[z:z+4]!=y[z:z+4] for z in range(0,len(x),4)) for x,y in zip(*pairs)]
        a,b=[x for x,_ in ends]
        if a[:8352]!=b[:8352] or ends[0][1]!=ends[1][1]:raise ValueError('successor')
        pages=Counter(hex(0xc0+z//256) for z in range(8192) if a[8619+z]!=b[8619+z])
        first=next((x//70224,y-x) for x,y in zip(*timers) if abs(y-x)>40)
        print(m,counts,pages,'first vector gap >40 dots',first)

if __name__=='__main__':run(*sys.argv[1:])
