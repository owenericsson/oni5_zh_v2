"""Bound eligibility from WaitResult through the first native column hook."""
import os, json, struct, sys
from pathlib import Path
from .keyed_check import ROOT,sha256,build_runner,route_input,capture,compare,reads
from .dialogue_tiles import prepare


def run(existing=None):
    folder=ROOT/'roms/build/keyed-abi'
    image=(folder/'prototype.gb').read_bytes()
    if sha256(image).hexdigest()!='8ff7008da47d505c55403dc68eb5dd358e18b53d9da92cd5695a0e3bf2215afb':raise ValueError('image')
    pc=json.loads((folder/'layout.json').read_bytes())['symbols']['WaitResult']-0x3c000
    os.environ.update(ONI_SLOT_WINDOW='1',ONI_RESULT_PC=str(pc),ONI_WAIT_PHASE='1')
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    need={g.key:len(g.patterns) for g in prepare(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip')[2]}
    if not existing:runner,boots,_=build_runner()
    root=Path(existing) if existing else runner.parent
    routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    common={k:(1<<56)-1 for k in need}
    windows=[]
    for model in ('dmg','sgb'):
        for label in ('east','west','auto'):
            if not existing:
                stream=route_input(routes[label],model)
                capture(runner,model,boots[model],image,label,[len(stream)//2],stream)
            path=root/f'{label}-{model}'
            base=ROOT/'local/m04/witness-hgr80gq8'/path.name
            if not compare(base,path):raise ValueError('baseline')
            hits=[(r[3]>>8,r[0]) for r in reads(base) if r[1]==48 and r[2]==pc and r[3]>>8]
            for expected,row in zip(hits,struct.iter_unpack('<6Q',(path/'window.bin').read_bytes()),strict=True):
                n,start,bg,refs,writes,end=row
                if expected!=(n,start) or end<start:raise ValueError('alignment')
                key=keys[n-1]
                name=key['group']
                common[name]&=~(bg|refs|writes)
                windows.append((end-start,writes,(bg|refs|writes)&int(key['sampled_unused_mask'],16)))
    if len(windows)!=218:raise ValueError('coverage')
    margin={k:v.bit_count()-need[k] for k,v in common.items()}
    print('frame delta',min(w[0] for w in windows),max(w[0] for w in windows),'writes',sum(bool(w[1]) for w in windows),'sample conflicts',sum(bool(w[2]) for w in windows))
    print('shortages',sum(v<0 for v in margin.values()),'worst',min(margin.items(),key=lambda x:x[1]))


if __name__=='__main__':run(*sys.argv[1:])
