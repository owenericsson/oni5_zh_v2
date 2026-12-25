"""Look for unused zero HRAM spans between keyed wait and first column."""
import json, os, struct, sys
from pathlib import Path
from .keyed_check import ROOT, build_runner, route_input, capture, sha256


def run(existing=None):
    folder=ROOT/'roms/build/keyed-abi'
    pc=json.loads((folder/'layout.json').read_bytes())['symbols']['WaitResult']-0x3c000
    if not existing:
        image=(folder/'prototype.gb').read_bytes()
        if sha256(image).hexdigest()!='8ff7008da47d505c55403dc68eb5dd358e18b53d9da92cd5695a0e3bf2215afb':raise ValueError('image')
        os.environ.update(ONI_RESULT_PC=str(pc),ONI_SCRATCH='1')
        runner,boots,_=build_runner()
        root=runner.parent
        routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
        for model in ('dmg','sgb'):
            for label in ('east','west','auto'):
                stream=route_input(routes[label],model)
                capture(runner,model,boots[model],image,label,[len(stream)//2],stream)
    else: root=Path(existing)
    pool=set(range(127)); active=hits=columns=0
    quiet=set(pool); frames=0
    files=list(root.glob('*/scratch.bin'))
    for f in files:
        pending=False
        for frame,key,live,values,access in struct.iter_unpack('<3I127s127s',f.read_bytes()):
            if key==257:
                frames+=1
                quiet.difference_update(i for i,v in enumerate(access) if v&5)
                continue
            if live!=pending:raise ValueError('broken window')
            pool.difference_update(i for i,v in enumerate(values) if v or access[i])
            if key==256:
                columns+=1; hits+=live; pending=False
            elif key:
                if pending: raise ValueError('nested')
                pending=True
            elif live:active+=1
        if pending:raise ValueError('missing first column')
    if hits!=218 or len(files)!=6:raise ValueError('coverage')
    if frames:
        if frames!=93600 or 0x3f not in pool&quiet or 0x29 in quiet:
            raise ValueError('FFBF eligibility or FFA9 positive control failed')
        print('frames, no reads or nonzero writes',frames,bytes(128+i for i in sorted(pool&quiet)).hex())
    print('hits,columns,intervening misses',hits,columns,active,'zero untouched',len(pool),bytes(128+i for i in sorted(pool)).hex())


if __name__=='__main__':run(*sys.argv[1:])
