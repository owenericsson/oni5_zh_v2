"""Price separate transfer and drawing streams; reject lossy packing."""
from pathlib import Path
import sys
from .joint_slots import ROOT,compile_ticks,run


def pack(slots,ticks,pool):
    order={}
    for _,refs in ticks:
        for ref in refs:order.setdefault(ref,len(order))
    if len(order)!=len(slots) or len(set(slots))!=len(slots) or not all(128<=s<184 for s in slots):raise ValueError('slots')
    if len(pool)!=len(order) or any(not 0<=i<1024 for i in pool):raise ValueError('patterns')
    transfers=b''.join(((s-128)<<10|i).to_bytes(2,'little') for s,i in zip(slots,pool,strict=True))
    draw=bytearray();skip=0
    for line,refs in ticks:
        if not refs and not line:
            skip+=1
            if skip==64:draw.append(63);skip=0
            continue
        if skip:draw.append(skip-1);skip=0
        if len(refs) not in (0,4,6):raise ValueError('tick')
        draw.append(64|(128 if line else 0)|len(refs))
        draw.extend(slots[order[ref]] for ref in refs)
    if skip:draw.append(skip-1)
    if len(ticks)>255:raise ValueError('length')
    return bytes([len(slots),len(ticks)])+transfers+draw


def unpack(raw):
    count,n=raw[:2];pos=2;loaded={};ticks=[]
    for i in range(count):
        if len(raw)<pos+2:raise ValueError('short transfer')
        word=int.from_bytes(raw[pos:pos+2],'little');pos+=2
        s=128+(word>>10)
        if s>=184 or s in loaded:raise ValueError('destination')
        loaded[s]=word&1023
    while pos<len(raw):
        code=raw[pos];pos+=1
        if code<64:ticks.extend([(False,())]*(code+1));continue
        size=code&63
        if not code&64 or size not in (0,4,6) or pos+size>len(raw):raise ValueError('draw')
        refs=tuple(raw[pos:pos+size]);pos+=size
        if not set(refs)<=loaded.keys():raise ValueError('unloaded')
        ticks.append((bool(code&128),refs))
    if len(ticks)!=n:raise ValueError('coverage')
    return loaded,ticks


def merge(raw):
    loaded,ticks=unpack(raw)
    out=bytearray(raw[:2]);seen=set();skip=0
    for line,refs in ticks:
        if not refs and not line:
            skip+=1
            if skip==64:out.append(63);skip=0
            continue
        if skip:out.append(skip-1);skip=0
        out.append(64|(128 if line else 0)|len(refs))
        for s in refs:
            if s in seen:out.append(s+72)
            else:
                if loaded[s]>=896:raise ValueError('pool index')
                out.extend((loaded[s]*56+s-128).to_bytes(2,'big'));seen.add(s)
    if skip:out.append(skip-1)
    if seen!=set(loaded):raise ValueError('unused')
    return bytes(out)


def split(blob):
    data=bytearray(blob[:2]);draw=bytearray();pos=2
    while pos<len(blob):
        code=blob[pos];pos+=1;draw.append(code)
        if code<64:continue
        for _ in range(code&63):
            a=blob[pos];pos+=1
            if a>=200:s=a-72
            else:
                index,slot=divmod(a*256+blob[pos],56);pos+=1;s=128+slot
                data.extend((slot<<10|index).to_bytes(2,'little'))
            draw.append(s)
    return unpack(data+draw)


def build(root,maps):
    tables,fail=run(root,maps,1024,0,1024,True)
    if fail:raise ValueError('deadlines')
    groups={};patterns={};pool={}
    for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        for g,_,line in lines:
            patterns[g.key]=g.patterns
            groups.setdefault(g.key,[]).extend((i==0,t) for i,t in enumerate(line))
    total=compact=reordered=0
    for name,ticks in groups.items():
        slots=tables[name];images=patterns[name]
        order=list(dict.fromkeys(ref for _,refs in ticks for ref in refs))
        ids=[pool.setdefault(images[i],len(pool)) for i in order]
        blob=pack(slots,ticks,ids);loaded,decoded=unpack(blob)
        merged=merge(blob);compact+=len(merged)
        again=split(merged)
        if again!=(loaded,decoded):raise ValueError('merged')
        reordered+=list(again[0])!=list(loaded)
        if list(loaded.items())!=list(zip(slots,ids,strict=True)):raise ValueError('mapping')
        for (line,refs),(flag,dests) in zip(ticks,decoded,strict=True):
            if line!=flag or [pool[images[i]] for i in refs]!=[loaded[s] for s in dests]:raise ValueError('image')
        total+=len(blob)
    if len(pool)!=808 or any(t[::2]!=t[1::2] for t in pool):raise ValueError('planes')
    print('groups',len(groups),'stream bytes',total,'delta',total-4323,'remaining before index/code',895+4323-total)
    print('merged',compact,'remaining before index/code',895+4323-compact,'reordered',reordered)
    if reordered:raise ValueError('transfer order')


if __name__=='__main__':build(*map(Path,sys.argv[1:]))
