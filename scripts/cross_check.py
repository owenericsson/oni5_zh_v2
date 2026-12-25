"""Replay all map and tile writes across adjacent groups, including the gap."""
import struct
from collections import Counter


def events(data):
    pos=0
    while pos<len(data):
        f,d,addr,val,pc=struct.unpack_from('<5I',data,pos);pos+=20
        image=None
        if not addr:
            image=data[pos:pos+2048];pos+=2048
            if len(image)!=2048:raise ValueError('short map')
        yield f*70224+d,addr,val,pc,image


def verify(rows,pair,plan,pcs):
    stage=-1;prev=-1;cells=None;times=[];intervals=[];writes=0
    borrowed={128+off//16 for n in pair for off,_ in plan[n]}
    for t,addr,val,pc,image in rows:
        if t<prev:raise ValueError('clock')
        prev=t
        if not addr:
            stage+=1
            if stage>=6 or val!=pair[stage//3] or pc!=pcs[stage%3]:raise ValueError(('unexpected anchor',stage,val,pc))
            if cells is not None and cells!=image:raise ValueError(('map drift',stage))
            cells=bytearray(image);counts=Counter(cells)
            slots={128+off//16 for off,_ in plan[val]}
            if stage%3==0:
                if slots.intersection(cells):raise ValueError('occupied at load')
                hits=[];loads=[];restores=[];cleared=None
            elif stage%3==1:
                if len(loads)!=len(plan[val]):raise ValueError('load count')
            else:
                if not hits or cleared is None or len(restores)!=len(loads):raise ValueError('incomplete handoff')
                intervals.append((loads[0],loads[-1],hits[0],cleared,restores[0],restores[-1]))
            times.append(t);continue
        if stage<0 or stage>=5:raise ValueError('outside window')
        if addr>=0x9800:
            if stage==2 and val in borrowed:raise ValueError(('gap reference',t,addr,val))
            i=addr-0x9800;counts[cells[i]]-=1;cells[i]=val;counts[val]+=1
            if val in slots:
                if stage%3!=1 or restores:raise ValueError(('early or stale reference',t,addr,val))
                hits.append(t)
            if hits and not any(counts[s] for s in slots):
                if cleared is None:cleared=t
            else:cleared=None
        else:
            if stage%3==2:raise ValueError(('gap write',t,addr))
            if any(counts[s] for s in slots):raise ValueError(('live overwrite',t,addr))
            (loads if stage%3==0 else restores).append(t);writes+=1
    if stage!=5:raise ValueError('missing pair')
    a,b=intervals
    margins=(a[4]-a[3],times[3]-times[2],b[0]-a[5],b[2]-b[1],b[4]-b[3])
    if min(margins)<=0:raise ValueError(('timing',margins))
    return writes,margins


def check_pair(path,pair,plan,pcs):
    rows=list(events((path/'cross.bin').read_bytes()))
    result=verify(rows,pair,plan,pcs)
    released,load=[t for t,addr,*_ in rows if not addr][2:4]
    state,=[x for x in struct.iter_unpack('<7I2048s',(path/'cycle.bin').read_bytes())
            if x[0]*70224+x[1]==released]
    if state[3] not in (0,pair[1]) or state[4]:raise ValueError('handoff state')
    print(path.name,'pair writes, margins (dots)',result,'pending after restore',state[3],
          'gap map writes',sum(released<t<load and addr>=0x9800 for t,addr,*_ in rows))
