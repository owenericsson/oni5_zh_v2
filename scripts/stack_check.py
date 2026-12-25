"""Check anchor packets and bracket differing inactive stack bytes by bus writes."""
import json, struct, sys
from pathlib import Path
from .prototype_trace import ROOT, inputs


def check(a,b,m):
    case=json.loads((ROOT/'tests/route.json').read_bytes())
    frames=list(inputs(case['new'],case['wait_before'].get(m,{}))[1].values())
    packet=struct.Struct('<8192s160s128s127s12s8192s%ds' % (4*(160*144 if m=='dmg' else 256*224)))
    data=[(p/'samples.bin').read_bytes() for p in (a,b)]
    count=min(len(frames),sum(f<=33620 for f in frames))
    if count!=39 or any(len(d)!=count*packet.size+8196 for d in data):raise ValueError('sample count')
    if data[0][-8196:]!=data[1][-8196:]: raise ValueError('battery')
    changes=[]
    for frame,x,y in zip(frames[:count],*(packet.iter_unpack(d[:-8196]) for d in data),strict=True):
        if x[:5]+x[6:]!=y[:5]+y[6:]: raise ValueError(('anchor',frame))
        sp=int.from_bytes(x[4][8:10],'little')
        for addr,(u,v) in enumerate(zip(x[5],y[5]),0xc000):
            if u!=v:
                if not 0xdf80<=addr<sp: raise ValueError(('active',frame,addr))
                changes.append((frame,addr,u,v))
    for side,p in enumerate((a,b)):
        raw=(p/'stack.bin').read_bytes()
        untouched=[]
        for frame,addr,*values in changes:
            lo,hi=0,len(raw)//12
            while lo<hi:
                mid=(lo+hi)//2
                if struct.unpack_from('<H',raw,mid*12)[0]<=frame:lo=mid+1
                else:hi=mid
            def event(step):
                for i in range(lo-(step<0),len(raw)//12 if step>0 else -1,step):
                    r=struct.unpack_from('<6H',raw,i*12)
                    if r[1]==addr and (step>0 or r[2]>=256):return r
                if step>0 and frame==frames[count-1] and struct.unpack_from('<H',raw,len(raw)-12)[0]>=frame+600:
                    return None
                raise ValueError('unbounded access')
            last,nxt=event(-1),event(1)
            if nxt is None:untouched.append(hex(addr))
            if last[2]!=256+values[side] or (nxt is not None and nxt[2]<256) or abs(last[5]-addr)>2:
                raise ValueError((p,frame,hex(addr),last,nxt))
        print(p.name,len(changes),'bytes',len(set(x[0] for x in changes)),'anchors; no further access',untouched)


if __name__=='__main__':
    root=Path(sys.argv[1])
    for m in ('dmg','sgb'):check(root/('compact-control-'+m),root/('dual-empty-'+m),m)
