"""Diagnostic group round trips, not pixel or input equivalence."""
import json, os, struct, sys
from pathlib import Path
from .keyed_check import ROOT, build_runner, route_input, capture, sha256, reads
from .dialogue_ticks import compile_ticks


def keys_between(stream, first, last):
    # cold_boot.c sets proto_n=i+1; byte 2*i+1 is a capture flag.
    if not 1 <= first <= last <= len(stream)//2:
        raise ValueError('invalid input range')
    return stream[2*(first-1):2*last:2]


def anchors(folder):
    return [(r[1],r[2],*r[7:13]) for r in reads(folder)
            if r[2] in (0x6e88,0x6e8b,0x1a7b)]


def run(existing=None):
    folder=ROOT/'roms/build/bounded-probe-b'
    image=(folder/'prototype.gb').read_bytes()
    layout=json.loads((folder/'layout.json').read_bytes())
    if sha256(image).hexdigest()!=layout['sha256']: raise ValueError('ROM mismatch')
    start,ready,done=[layout['symbols'][k]-0x3c000 for k in ('WaitResult','ProbeReady','ProbeDone')]
    os.environ.update(ONI_RESULT_PC=str(start),ONI_PROBE_PC=f'{ready},{done}',ONI_WAIT_PHASE='1')
    routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    if not existing:
        runner,boots,_=build_runner()
        root=runner.parent
        print(root.name,flush=True)
        for m in ('dmg','sgb'):
            stream=route_input(routes['east'],m)
            capture(runner,m,boots[m],image,'east',[len(stream)//2],stream)
    else: root=Path(existing)
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    expected={}
    for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip'):
        for g,y,ticks in lines:
            tiles=expected.setdefault(g.key,{})
            for refs in ticks:
                for ref in refs: tiles[ref]=g.patterns[ref]
    for m in ('dmg','sgb'):
        path=root/f'east-{m}'
        stream=route_input(routes['east'],m)
        edges=0
        loaded=[]; entry=None; hits=[]
        for row in struct.iter_unpack('<8I896s',(path/'probe.bin').read_bytes()):
            frame,dot,pc,n,sp,de,ime,joy,v=row
            name=keys[n-1]['group']; now=frame*70224+dot
            if not ime: raise ValueError((name,'IME',pc))
            if pc==start:
                if entry: raise ValueError('nested')
                entry=(n,sp,v,now); mid=None; hits.append(n); begin=frame
                continue
            if not entry or (n,sp+6)!=entry[:2]: raise ValueError((name,'stack'))
            if pc==ready:
                data=b''.join(expected[name].values())
                if de!=0x8800+len(data) or v!=data+entry[2][len(data):]:raise ValueError((name,'load',frame,de,len(data)))
                mid=now
            elif pc==done:
                if v!=entry[2]:raise ValueError((name,'restore',frame))
                if mid:
                    loaded.append((name,mid-entry[3],now-mid))
                    edges+=len(set(keys_between(stream,begin,frame)))>1
                entry=None
            else: raise ValueError(pc)
        if entry: raise ValueError('truncated')
        base=ROOT/'local/m04/witness-z30hfre8'/path.name
        expected_anchors=anchors(base)
        if not expected_anchors or anchors(path)!=expected_anchors:
            raise ValueError('event control mismatch')
        print(m,'anchors',len(expected_anchors),'focus keys 9257..9261',keys_between(stream,9257,9261).hex())
        old=json.loads((ROOT/'roms/build/keyed-abi/layout.json').read_bytes())['symbols']['WaitResult']-0x3c000
        ref=[r[3]>>8 for r in reads(base) if r[1]==48 and r[2]==old and r[3]>>8]
        pending=None; returned=[]
        for r in reads(path):
            if r[2]==start and r[1]==48 and r[3]>>8:
                if pending: raise ValueError('missing return')
                pending=r
            elif pending and r[2]==0xd1a:
                if pending[7]+14!=r[7] or pending[10:12]!=r[10:12] or not r[12]: raise ValueError('return state')
                returned.append(pending[3]>>8); pending=None
        focus=[x for x in loaded if '1342C' in x[0]]
        if hits!=ref or returned!=hits or len(focus)!=1 or len(loaded)!=15: raise ValueError('coverage')
        print(path.name,len(returned),len(loaded),focus,'input-change windows',edges,'max dots',max(x[1] for x in loaded),max(x[2] for x in loaded))


if __name__=='__main__':run(*sys.argv[1:])
