"""Compare actual acceleration polls and page exits with fixed and extended holds."""
from .cycle_check import ROOT,route_input,build_runner,capture,sha256
from .keyed_check import reads
from pathlib import Path
import json,os,sys


def extend(data,start,extra):
    keys=data[::2];i=start-1
    if i<1 or keys[i-1] or keys[i]!=16 or extra<1:raise ValueError('edge')
    while i<len(keys) and keys[i]==16:i+=1
    if i+extra>=len(keys) or any(keys[i:i+extra+1]):raise ValueError('merged')
    out=bytearray(data);out[2*i:2*(i+extra):2]=bytes([16])*extra
    return out


def control(rows):
    return [(r[2],r[1],r[7],r[8],r[11],r[12]) for r in rows if r[2] in (0x6e88,0x6e8b,0x176e,0x1829,0x186a,0x18cb,0x1882)]


def burst(rows,i):
    return [(r[0],r[3]>>8) for r in rows[i+1:] if r[2]==0x1915][:4]


def confirmations(rows,stream):
    keys=stream[::2];edges=[]
    for r in rows:
        if r[2]!=0x18cb:continue
        i=r[0]-1
        while i>=0 and not keys[i]:i-=1
        if i<0 or r[0]-1-i>3:raise ValueError(('unmatched exit',r[0]))
        while i and keys[i-1]:i-=1
        if edges and i<=edges[-1][0]:raise ValueError('reused press')
        edges.append((i,keys[i],r[11]))
    return edges


def run(existing=None):
    routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    if not existing:
        os.environ['ONI_INPUT_EDGES']='1'
        runner,boots,_=build_runner();root=runner.parent
        images=[]
        for name,digest in [('keyed-abi','8ff7008da47d505c55403dc68eb5dd358e18b53d9da92cd5695a0e3bf2215afb'),('cycle-probe-a','33bf2c10b752c9257fb2015e75d58cb2b75f41c1ec5c6f705c01c4a2f56d6a31')]:
            image=(ROOT/'roms/build'/name/'prototype.gb').read_bytes()
            if sha256(image).hexdigest()!=digest:raise ValueError(name)
            images.append(image)
    else:root=Path(existing)
    for model in ('dmg','sgb'):
        start,extra=(10061,5) if model=='dmg' else (12101,3)
        for label in ('east','west','auto'):
            variants=['base','fixed','held'] if (label,model)!=('auto','sgb') else ['base','fixed']
            samples=[]
            for mode in variants:
                tag=label+'-'+mode
                if not existing:
                    stream=route_input(routes[label],model)
                    if mode=='held':stream=extend(stream,start,extra)
                    capture(runner,model,boots[model],images[int(mode!='base')],tag,[len(stream)//2],stream)
                samples.append(list(reads(root/f'{tag}-{model}')))
            ref=control(samples[0]);actual=control(samples[-1])
            original=route_input(routes[label],model)
            held=extend(original,start,extra) if len(samples)==3 else original
            if confirmations(samples[0],original)!=confirmations(samples[-1],held):raise ValueError((tag,'confirmation mapping'))
            if label!='auto' and sum(x[0]==0x6e88 and x[4]==(0xe45 if label=='east' else 0xe6c) for x in actual)!=2:raise ValueError('reentry')
            if ref!=actual:
                i=next((j for j,(x,y) in enumerate(zip(ref,actual)) if x!=y),min(len(ref),len(actual)))
                raise ValueError((tag,model,i,ref[i:i+1],actual[i:i+1]))
            print(label,model,'scroll,manual,auto',*[sum(x[0]==pc for x in ref) for pc in (0x1829,0x18cb,0x1882)])
            if len(samples)==3:
                edges=[burst(rows,next(i for i,r in enumerate(rows) if r[2]==0x176e and start<=r[0]<start+12)) for rows in samples]
                if [[v for _,v in group] for group in edges]!=[[1]*4,([0]*4 if model=='dmg' else [1,0,0,0]),[1]*4]:raise ValueError('unexpected held samples')
                print('base/fixed/held polls',edges)


if __name__=='__main__':run(*sys.argv[1:])
