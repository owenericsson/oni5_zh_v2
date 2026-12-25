"""Bounded 3B experiment: stop at first release, no playable exit."""
from .transfer_check import ROOT,plans,build_runner,capture,route_input,sha256
from .keyed_check import reads
from .live_slots import compile_plans
from pathlib import Path
import os,json,sys,struct


def run(existing=None):
    folder=ROOT/'roms/build/resident-stop-b';s=json.loads((folder/'layout.json').read_bytes())['symbols']
    a,b,c,col=[s[k]-0x3c000 for k in ('ProbeGroup','ProbeReady','ResidentBoundary','ResidentColumn')]
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys'];plan=plans(keys)
    ticks={name:n for groups in compile_plans()[0].values() for _,name,n in groups}
    if not existing:
        image=(folder/'prototype.gb').read_bytes()
        if sha256(image).hexdigest()!='47368808492073d31fbacafe228814768b21f03393e3b24df69d5061bea10f02':raise ValueError('image')
        queued=next(i for i,k in enumerate(keys,1) if k['group']=='EV-57-ROM13395:1')
        os.environ.update(ONI_BRIDGE=str(col),ONI_RESULT_PC=str(a),ONI_PROBE_PC=f'{b},{c}',ONI_TRANSFER='1',ONI_RESIDENT=str(queued))
        runner,boots,_=build_runner();root=runner.parent
        routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    else:root=Path(existing)
    for model in ('dmg','sgb'):
        if not existing:
            stream=route_input(routes['east'],model)[:2*8800]
            capture(runner,model,boots[model],image,'east',[8800],stream)
        p=root/f'east-{model}'
        samples=list(struct.iter_unpack('<8I896s',(p/'probe.bin').read_bytes()))
        if [r[2] for r in samples]!=[a,b,c]:raise ValueError(('boundary',len(samples),[r[:4] for r in samples[:3]]))
        entry,ready,end=samples;n=entry[3];name=keys[n-1]['group'];expect=bytearray(entry[-1])
        if name!='EV-57-ROM13395:0' or len(plan[n])<32:raise ValueError(name)
        for row,(offset,value) in zip(struct.iter_unpack('<6H',(p/'transfer.bin').read_bytes()),plan[n],strict=True):
            if row[:2]!=(n,1) or row[3:]!=(0x8800+offset,value,0):raise ValueError(row)
            expect[offset]=value
        columns=sum(r[1]==48 and r[2]==col for r in reads(p))
        if expect!=ready[-1] or expect!=end[-1] or columns!=ticks[name]:raise ValueError((columns,ticks[name],expect==ready[-1],expect==end[-1]))
        print(model,name,columns,len(plan[n]),ready[0],end[0])


if __name__=='__main__':run(*sys.argv[1:])
