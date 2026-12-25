"""Three natural handoff paths with resident diagnostic tile pairs."""
from .transfer_check import ROOT,plans,check,build_runner,capture,route_input,sha256,shift_pulse
from pathlib import Path
import os,json,sys


def align_edge(stream,base,actual):
    """First burst that loses acceleration: leave three held frames after entry."""
    from .keyed_check import reads
    def columns(p):return (r for r in reads(p) if r[2]==0x176e)
    keys=stream[::2];edge=None
    for old,new in zip(columns(base),columns(actual)):
        if old[11]!=new[11]:raise ValueError('cursor diverged before edge')
        i=old[0]-1
        if keys[i]==16:
            j=i
            while j+1<len(keys) and keys[j+1]==16:j+=1
            if new[0]>=j+1 and (edge is None or edge[1]!=j):edge=(i,j,new[0])
        if new[0]-old[0]>10:
            if not edge or i-edge[1]>6:raise ValueError('no matching acceleration edge')
            start,end,entry=edge
            while start and keys[start-1]==16:start-=1
            delta=entry+3-(end+1)
            print(actual.name,'A',start+1,end+1,'shift',delta)
            return shift_pulse(stream,start+1,delta)
    return stream


def coverage_ok(seen,keys,full):
    catalog={k['group'] for k in keys}
    return seen==catalog if full else seen<=catalog


def run(existing=None,align=False,full=False,cross=False,pair_copy=False):
    folder=ROOT/'roms/build'/('pair-probe-a' if pair_copy else 'cycle-probe-a');s=json.loads((folder/'layout.json').read_bytes())['symbols']
    pcs=[s[k]-0x3c000 for k in ('ProbeGroup','ProbeReady','CycleDone','ProbeCopy','ProbeIndex','ResidentBoundary')]
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys'];plan=plans(keys)
    if cross:
        from .cross_check import check_pair
        names=('13671:0','13699:0') if cross is True else cross.split(',')
        if len(names)!=2:raise ValueError('expected two adjacent ROM group suffixes')
        pair=[next(i for i,k in enumerate(keys,1) if k['group']=='EV-57-ROM'+name) for name in names]
        os.environ['ONI_CROSS']=','.join(map(str,pair))
    if not existing:
        image=(folder/'prototype.gb').read_bytes()
        digest='3e35548ae156895553302bd7830a29f1c33a011c63af6e8c1f895c93b3853287' if pair_copy else '33bf2c10b752c9257fb2015e75d58cb2b75f41c1ec5c6f705c01c4a2f56d6a31'
        if sha256(image).hexdigest()!=digest:raise ValueError('image')
        os.environ.update(ONI_CYCLE=str(pcs[5]),ONI_RESULT_PC=str(pcs[0]),ONI_PROBE_PC=f'{pcs[1]},{pcs[2]}',ONI_TRANSFER='1')
        runner,boots,_=build_runner();root=runner.parent
        routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    else:root=Path(existing)
    labels=('east','west','auto') if full else ('east',)
    for model in ('dmg','sgb'):
        for label in labels:
            if not existing:
                stream=route_input(routes[label],model)
                if align:
                    route=f'{label}-{model}'
                    stream=align_edge(stream,ROOT/'local/m04/witness-z30hfre8'/route,ROOT/'local/m04/witness-z0a9c27p'/route)
                capture(runner,model,boots[model],image,label,[len(stream)//2],stream)
    total=0;errors=[]
    for model in ('dmg','sgb'):
        seen=set()
        for label in labels:
            try:names=check(root/f'{label}-{model}',keys,plan,pcs,cycle=True)
            except ValueError as exc:
                errors.append((label,model,str(exc)[:160]));continue
            total+=len(names);seen.update(names)
            if cross:check_pair(root/f'{label}-{model}',pair,plan,pcs)
        # East repeats one group; only the union of routes covers the catalog.
        if not coverage_ok(seen,keys,full):errors.append((model,'groups',len(seen)))
    if errors or total!=(218 if full else 84):raise ValueError((total,errors))
    print('verified',total)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('existing',nargs='?')
    parser.add_argument('--align',action='store_true')
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--pair-copy',action='store_true')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--cross',action='store_true')
    mode.add_argument('--cross-pair',dest='cross',metavar='OFFSET:INDEX,OFFSET:INDEX')
    run(**vars(parser.parse_args()))
