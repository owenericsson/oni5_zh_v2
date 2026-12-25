"""Compare actual SameBoy pixels with independent 12px text prefixes."""
from collections import Counter
import mmap
from .batch_check import ROOT,compile_ticks,struct,sys,json,Path


def stages(g):
    blank=b'\xff'*144
    lines=[blank]*48
    yield b''.join(lines)
    for i,refs in enumerate(g.rows):
        if i>=3:
            lines=lines[16:]+[blank]*16
            yield b''.join(lines)
        offset=16*min(2,i)
        full=[bytes(0 if g.patterns[r][2*(y%8)] & (128>>bit) else 255
                    for r in refs[y//8] for bit in range(8)) for y in range(16)]
        for width in range(12,len(full[0])+1,12):
            for y,row in enumerate(full):lines[offset+y]=row[:width]+blank[width:]
            yield b''.join(lines)


def crop(d,f,y):
    p=(f-3300)*23040+160*y+8
    return b''.join(d[j:j+144] for j in range(p,p+48*160,160))


def windows(p):
    data=(p/'audit.bin').read_bytes();i=0;phase=0
    while i<len(data):
        f,a,v,pc,src,c=struct.unpack_from('<6I',data,i);i+=24
        if not a:
            i+=2048
            if phase==0:begin=f;starts=[]
            if phase==2:yield v,begin,starts,last,f
            phase=(phase+1)%3
        if a==1:
            if src%256==0:starts.append(f)
            last=f


def check(p,images):
    stats=Counter();examples=[]
    path=p/'ink.bin' if (p/'ink.bin').exists() else p/'display.bin'
    with path.open('rb') as fp,mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as d:
        for n,begin,starts,last,end in windows(p):
            choices=images[n];lookup={s:i for i,s in enumerate(choices)}
            ys=[y for y in (8,88) if any(crop(d,f,y)==choices[-1] for f in range(last,last+5))]
            if len(ys)!=1:stats['location']+=1;examples.append((n,last,'location'));continue
            y=ys[0];prev=0;errors=[]
            for f in range(begin,last+2):
                pixels=crop(d,f,y);idx=lookup.get(pixels)
                if idx is None or idx<prev:
                    diff=sum(a!=b for a,b in zip(pixels,choices[prev]))
                    why='scroll' if any(-30<=f-t<=1 for t in starts[3:]) else 'first' if prev==0 else 'text'
                    stats[(y,why)]+=1;errors.append((f,prev,diff))
                else:prev=idx;stats['ok']+=1
            if errors:examples.append((n,y,len(errors),errors[0]))
    print(p.name,dict(stats),examples[:12])
    return not examples


def images():
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    groups={g.key:g for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip') for g,_,_ in lines}
    return {i:list(stages(groups[k['group']])) for i,k in enumerate(keys,1)}


if __name__=='__main__':
    expected=images();root=Path(sys.argv[1])
    if not all([check(root/f'{l}-{m}',expected) for m in ('dmg','sgb') for l in ('east','west','auto')]):sys.exit(1)
