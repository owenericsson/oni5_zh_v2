"""Compare real GB group results with independently selected control waits."""
import json, os, sys
from collections import Counter
from pathlib import Path
from .dual_compare import ROOT,sha256,build_runner,route_input,capture,record,compare,reads
from .prior_wait import scan
from .stack_check import check


def results(base,path,pc,groups,table):
    waits,selected=scan(base,table)
    order=list(waits)
    counts=Counter()
    index=0
    pending=None
    gateway=None
    for r in reads(path):
        if r[2]==0x61 and r[8]==0x8b:
            gateway=r
        if r[2]==pc and r[1]==0x30:
            if gateway is None or gateway[4:6]!=r[4:6] or gateway[7]!=r[7]+12:
                raise ValueError(('legacy input BC/DE',path.name,r[0]))
            gateway=None
            if pending is not None or r[8]!=0x70:raise ValueError('unexpected result')
            pending=r
        if r[2]!=0xd1a:continue
        caller=r[8]
        if caller in (0x7ac1,0x18c4):
            if pending is None or pending[7]+14!=r[7] or pending[10:12]!=r[10:12]:raise ValueError('missing result')
            n=pending[3]>>8
            target=order[index+(caller==0x7ac1)]
            expected=selected[target][0] if target in selected else None
            if groups[n]!=expected:raise ValueError((path.name,index,n,expected))
            counts['hit' if n else 'miss']+=1
            pending=None
        elif pending is not None:
            if caller not in (0x1be8,0x6323) or pending[3]>>8:raise ValueError('shared hit')
            pending=None
        index+=1
    if pending or index!=len(order) or counts['hit']!=len(selected):raise ValueError('coverage')
    counts['excluded']=index-counts['hit']
    return counts


def run(existing=None):
    folder=ROOT/'roms/build/keyed-abi'
    image=(folder/'prototype.gb').read_bytes()
    if sha256(image).hexdigest()!='8ff7008da47d505c55403dc68eb5dd358e18b53d9da92cd5695a0e3bf2215afb':raise ValueError('image')
    pc=json.loads((folder/'layout.json').read_bytes())['symbols']['WaitResult']-0x3c000
    groups=[None]+[r['group'] for r in json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']]
    table={(r['kind'],r['bank'],r['cursor']):r['group'] for r in json.loads((ROOT/'data/preload-keys.json').read_bytes())['keys']}
    os.environ.update(ONI_WAIT_PHASE='1',ONI_RESULT_PC=str(pc))
    if not existing:
        runner,boots,_=build_runner()
    root=Path(existing) if existing else runner.parent
    routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    totals=Counter()
    for m in ('dmg','sgb'):
        seen=set()
        returns=0
        for label in ('east','west','auto'):
            if not existing:
                stream=route_input(routes[label],m)
                capture(runner,m,boots[m],image,label,[len(stream)//2],stream)
            path=root/f'{label}-{m}'
            base=ROOT/'local/m04/witness-zk_ln9p7'/path.name
            if not compare(base,path):raise ValueError('checkpoint')
            totals.update(results(base,path,pc,groups,table))
            for r in reads(path):
                if r[2]==pc and r[1]==0x30 and r[3]>>8:seen.add(r[3]>>8)
                returns+=r[2]==0xd47
        if seen!=set(range(1,43)) or returns!={'dmg':15541,'sgb':15491}[m]:
            raise ValueError('group or return coverage')
    print(totals,flush=True)
    if totals!={'hit':218,'miss':434,'excluded':30818}:raise ValueError('totals')
    os.environ.update(ONI_STACK_ACCESS='1',ONI_WAIT_MAPS='1')
    for m in ('dmg','sgb'):
        if not existing:
            control=(ROOT/'roms/build/compact-control/prototype.gb').read_bytes()
            record(runner,m,boots[m],control,'base',idle_tail=600)
            record(runner,m,boots[m],image,'keyed',idle_tail=600)
        path=root/f'keyed-{m}'
        base=root/f'base-{m}'
        if not compare(base,path):raise ValueError('legacy')
        legacy=results(base,path,pc,groups,table)
        print('legacy',legacy)
        if legacy['hit']!=40:raise ValueError('legacy coverage')
        check(base,path,m)


if __name__=='__main__':run(*sys.argv[1:])
