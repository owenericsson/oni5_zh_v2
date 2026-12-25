"""Compare actual writes to independent per-group tile plans and entry VRAM."""
import json, os, struct, sys
from pathlib import Path
from .probe_check import ROOT, build_runner, route_input, capture, sha256, compile_ticks, anchors
from .handoff import windows


def plans(keys):
    pool={}
    for f in (ROOT/'local/m04/witness-z30hfre8').glob('*/handoff.bin'):
        for name,_,_,free in windows(f.parent,keys):
            pool.setdefault(name,set(free)).intersection_update(free)
    groups={}
    for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        for g,y,ticks in lines:
            tiles=groups.setdefault(g.key,{})
            for refs in ticks:
                for ref in refs:tiles[ref]=g.patterns[ref]
    result={}
    for i,k in enumerate(keys,1):
        name=k['group']; tiles=groups[name]
        if not 0<len(tiles)<=len(pool[name]):raise ValueError(name)
        result[i]=[(16*(slot-128)+j,v) for slot,tile in zip(sorted(pool[name]),tiles.values()) for j,v in enumerate(tile)]
    return result


def check(path,keys,plan,pcs,cycle=False):
    base=ROOT/'local/m04/witness-z30hfre8'/path.name
    ref=[name for name,*_ in windows(base,keys)]
    trace=iter(struct.iter_unpack('<6H',(path/'transfer.bin').read_bytes()))
    samples=iter(struct.iter_unpack('<8I896s',(path/'probe.bin').read_bytes()))
    total=0; peak=[0,0]
    exits={}; queued=0
    if cycle:states=iter(struct.iter_unpack('<7I2048s',(path/'cycle.bin').read_bytes()))
    for i,name in enumerate(ref):
        a,b,c=[next(samples,None) for _ in range(3)]
        if c is None:raise ValueError((path.name,'missing transfer',i+1,name,total))
        n=a[3]
        if keys[n-1]['group']!=name or [r[2] for r in (a,b,c)]!=pcs[:3] or any(r[3]!=n or not r[6] for r in (a,b,c)) or a[4]-4!=b[4] or (not cycle and b[4]!=c[4]):
            raise ValueError((path.name,name,a[:7],b[:7],c[:7]))
        if cycle:
            before,after=next(states,None),next(states,None)
            if after is None:raise ValueError(('missing cycle',name))
            addr=before[2]; pending=before[4]
            if addr not in (0x17fe,0x1a59,0x1bd8) or not before[5] or before[6]-4!=c[4] or after[:2]!=c[:2]:raise ValueError(('exit',name,before[:7],after[:7]))
            if (before[3]&127)!=64+n or after[3:5]!=(pending,0) or (pending and (pending>len(keys) or i+1>=len(ref) or keys[pending-1]['group']!=ref[i+1])):raise ValueError(('queue',name,before[:7],after[:7]))
            if (before[0],before[1])<=b[:2]:raise ValueError(('release before ready',name))
            for state in (before,after):
                overlap=set(state[-1])&{128+o//16 for o,_ in plan[n]}
                if overlap:raise ValueError(('live',name,state[:7],sorted(overlap)))
            exits[hex(addr)]=exits.get(hex(addr),0)+1;queued+=bool(pending)
        image=bytearray(a[-1]); total+=2*len(plan[n])
        for phase,begin,end in ((1,a,b),(2,before if cycle else b,c)):
            duration=(end[0]-begin[0])*70224+end[1]-begin[1]
            if duration<=0:raise ValueError('clock')
            peak[phase-1]=max(peak[phase-1],duration)
            for offset,val in plan[n]:
                if phase==2:val=a[-1][offset]
                row=next(trace)
                if row[:2]!=(n,phase) or not pcs[3]<=row[2]<pcs[4] or row[3:]!=(0x8800+offset,val,0):
                    raise ValueError((path.name,name,phase,offset,val,row))
                image[offset]=val
            if image!=end[-1]:raise ValueError((path.name,name,phase,'snapshot'))
    if next(samples,None) or next(trace,None):raise ValueError('extra load')
    if cycle:
        if next(states,None) or len(exits)!=3:raise ValueError(('coverage',exits))
        print('exits',exits,'queued',queued)
    if anchors(base)!=anchors(path): raise ValueError((path.name,'control anchors'))
    print(path.name,len(ref),total,peak,flush=True)
    return ref


def shift_pulse(stream,frame,delta):
    # Shift only one complete held interval, preserving the frame sampling flags.
    keys=stream[::2]; i=frame-1
    if not 0<i<len(keys) or keys[i]!=16 or keys[i-1]:raise ValueError('not an A edge')
    j=i+1
    while j<len(keys) and keys[j]==16:j+=1
    if not 0<delta or j+delta>=len(keys) or any(keys[j:j+delta+1]):raise ValueError('merged input')
    result=bytearray(stream)
    result[2*i:2*(j+delta):2]=bytes(delta)+keys[i:j]
    return result


def run(existing=None,align=False):
    folder=ROOT/'roms/build/column-probe-a'
    s=json.loads((folder/'layout.json').read_bytes())['symbols']
    pcs=[s[k]-0x3c000 for k in ('ProbeGroup','ProbeReady','ProbeDone','ProbeCopy','ProbeIndex')]
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']; plan=plans(keys)
    if not existing:
        image=(folder/'prototype.gb').read_bytes()
        if sha256(image).hexdigest()!='15f4df4e37aeda992076c7c5cc659acb717e10a6e2fe14fec084c41d59dc0d73':raise ValueError('ROM')
        os.environ.update(ONI_RESULT_PC=str(pcs[0]),ONI_PROBE_PC=f'{pcs[1]},{pcs[2]}',ONI_TRANSFER='1')
        runner,boots,_=build_runner();root=runner.parent
        routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    else:root=Path(existing)
    count=0
    for model in ('dmg','sgb'):
        seen=set()
        for label in ('east','west','auto'):
            if not existing:
                stream=route_input(routes[label],model)
                if align and label=='auto':stream=shift_pulse(stream,10061,1)
                capture(runner,model,boots[model],image,label,[len(stream)//2],stream)
            names=check(root/f'{label}-{model}',keys,plan,pcs)
            count+=len(names);seen.update(names)
        if len(seen)!=42:raise ValueError('groups')
    if count!=218:raise ValueError('hits')


if __name__=='__main__':
    if sys.argv[1:]==['--align']:run(align=True)
    else:run(*sys.argv[1:])
