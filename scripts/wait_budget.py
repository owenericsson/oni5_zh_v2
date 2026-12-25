"""ADR-006: timing is necessary, never sufficient for input compatibility."""
from .return_check import loops, clock, measure, polls
from .dialogue_semantics import ROOT, batch, route_input, build_runner, capture, sha256, L, reads
from itertools import accumulate, groupby
from pathlib import Path
import sys, os


def inspect(tag):
    a,b=[ROOT/f'local/m04/witness-{d}/{tag}' for d in ('muyzxsu3','5mpg62xj')]
    phases=list(measure(a,b,tag));r,t=clock(a);s,u=clock(b)
    if polls(r,t)[0]!=polls(s,u)[0]:raise ValueError('dispatch')
    blocks=[];delta=[]
    for x,y in zip(loops(r,t),loops(s,u),strict=True):
        if x[0]!=y[0]:raise ValueError('loop identity')
        if any(z[k][0]<w[4] and z[k][1]>w[3] for z in phases for k,w in [('retail',x),('cycle',y)]):continue
        dots=y[4]-y[3]-x[4]+x[3];delta.append(dots)
        if abs(y[2]-x[2])>2 or abs(dots)>140448:raise ValueError((tag,x,y))
        if x[2]!=y[2]:blocks.append((x,y))
    print(tag,len(delta),len(blocks),'max abs dots',max(map(abs,delta)),'peak cumulative',max(map(abs,accumulate(delta))),flush=True)
    return blocks


def run(root=None):
    if root is None:
        os.environ.update(ONI_EVENT_TIMING='1',ONI_INPUT_EDGES='1',ONI_SEMANTICS='1',ONI_STATE_BUS='1',ONI_WAIT_BUS='1')
        runner,boots,rom=build_runner();print(runner.parent,flush=True)
        candidate=(ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
        if sha256(candidate).hexdigest()!=L:raise ValueError('image')
    for m in ('dmg','sgb'):
        for label,route in batch['routes'].items():
            tag=label+'-'+m;blocks=inspect(tag);stream=route_input(route,m);images=[]
            for j in range(2):
                frames=sorted({f for pair in blocks for _,start,n,*_ in [pair[j]] for f in range(start-1,start+n+3)})
                frames.append(len(stream)//2)
                name=str(j)+label
                p=Path(root)/(name+'-'+m) if root else capture(runner,m,boots[m],(rom,candidate)[j],name,frames,stream)
                data=(p/'frames.bin').read_bytes();size=16811+(92160 if m=='dmg' else 229376)
                if len(data)!=len(frames)*size+8196:raise ValueError('frames')
                images.append({f:sha256(data[i*size+16811:(i+1)*size]).digest() for i,f in enumerate(frames)})
            for pair in blocks:
                seq=[]
                for table,(_,start,n,*_) in zip(images,pair):
                    seq.append([v for v,_ in groupby(table[f] for f in range(start-1,start+n+3))])
                if seq[0]!=seq[1]:raise ValueError((tag,pair[0][1],'animation'))
                print(tag,pair[0][1],len(seq[0]),'ordered images match',flush=True)


def isolated():
    """Diagnostic only: leave the first divergent A pulse intact, then idle."""
    os.environ.update(ONI_EVENT_TIMING='1',ONI_SEMANTICS='1',ONI_INPUT_EDGES='1')
    runner,boots,rom=build_runner()
    stream=bytearray(route_input(batch['routes']['east'],'dmg')[:2*10200])
    if stream[20200:20212:2]!=bytes([16])*6:raise ValueError('A pulse')
    stream[20212:]=bytes(len(stream)-20212)
    candidate=(ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
    if sha256(candidate).hexdigest()!=L:raise ValueError('image')
    accepted=[]
    for j,image in enumerate((rom,candidate)):
        path=capture(runner,'dmg',boots['dmg'],image,str(j)+'isolated',[10107,10148,10200],stream)
        accepted.append([x[11] for x in reads(path) if x[0]>10050 and x[2]==0x18cb])
    if accepted!=[[0x3544],[0x3544]]:raise ValueError(('isolated confirmation',accepted))

if __name__=='__main__':
    if sys.argv[1:]==['--isolated']:isolated()
    else:run(*sys.argv[1:])
