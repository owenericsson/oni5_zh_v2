"""05D-3A: compare Gateway returns with the two displaced LD HL instructions."""
from collections import Counter
from .transfer_check import ROOT,plans,check,build_runner,capture,route_input,sha256
from .keyed_check import reads
from pathlib import Path
import json,os,sys


def bridges(rows,pc):
    start=None; pending=None; hit=False; counts=Counter()
    for r in rows:
        addr=r[2]
        if addr in (0x1bae,0x1bd5):
            if start or pending is not None:raise ValueError('nested bridge')
            start=r;hit=False
        elif addr==pc and r[1]==48:
            if not start or hit or r[7]+14!=start[7]:raise ValueError('candidate stack')
            hit=True
        elif addr in (0x1bb1,0x1bd8):
            if not start or start[2]+3!=addr:raise ValueError('unpaired return')
            expect=6 if addr==0x1bb1 else 0xd083
            for i in (1,3,4,5,6,7,8,9,10,11,12,14):
                if (expect if i==6 else start[i])!=r[i]:raise ValueError(('register',addr,r[0],i,start[i],r[i]))
            if addr==0x1bb1:pending=hit
            elif not hit:raise ValueError('map bridge missed')
            else:counts['map']+=1
            start=None
        elif addr==0x1bbc:
            if pending!=(r[8] in (0x17fe,0x1a59)):raise ValueError(('frame caller',r[8],pending))
            counts[hex(r[8]) if pending else 'excluded']+=1;pending=None
    if start or pending is not None:raise ValueError('truncated bridge')
    return counts


def run(existing=None):
    folder=ROOT/'roms/build/release-bridge-a';s=json.loads((folder/'layout.json').read_bytes())['symbols']
    pcs=[s[k]-0x3c000 for k in ('ProbeGroup','ProbeReady','ProbeDone','ProbeCopy','ProbeIndex')]
    pc=s['ReleaseCandidate']-0x3c000
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys'];plan=plans(keys)
    if not existing:
        image=(folder/'prototype.gb').read_bytes()
        if sha256(image).hexdigest()!='47490ff5288de6ea42a52204cab0bdc07d2ff0efb6741e62fff12d9667dfde4d':raise ValueError('image')
        os.environ.update(ONI_BRIDGE=str(pc),ONI_RESULT_PC=str(pcs[0]),ONI_PROBE_PC=f'{pcs[1]},{pcs[2]}',ONI_TRANSFER='1')
        runner,boots,_=build_runner();root=runner.parent
        routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    else:root=Path(existing)
    for model in ('dmg','sgb'):
        label='east'
        if not existing:
            stream=route_input(routes[label],model)
            capture(runner,model,boots[model],image,label,[len(stream)//2],stream)
        path=root/f'{label}-{model}'
        counts=bridges(reads(path),pc)
        print(model,counts)
        if len(counts)!=4:raise ValueError('coverage')
        check(path,keys,plan,pcs)


if __name__=='__main__':run(*sys.argv[1:])
