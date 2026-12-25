"""05E: compare retail route events against cycle and independent hold traces."""
import os,sys,json,struct
from pathlib import Path
from .advance_check import ROOT,reads,control,confirmations,extend,build_runner,route_input,capture,sha256
from .prior_wait import scan


def run(existing=None):
    if existing:root=Path(existing)
    else:
        os.environ.update(ONI_WAIT_PHASE='1',ONI_WAIT_MAPS='1',ONI_INPUT_EDGES='1')
        runner,boots,image=build_runner();root=runner.parent
        if sha256(image).hexdigest()!='870f83f781c103925f206f35b71cdda6a0493e5b4c70d70b49cade145c35f127':raise ValueError('retail')
    table={(k['kind'],k['bank'],k['cursor']):k['group'] for k in json.loads((ROOT/'data/preload-keys.json').read_bytes())['keys']}
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
    for m in ('dmg','sgb'):
        seen=set()
        for label in ('east','west','auto'):
            stream=route_input(routes[label],m);tag=label+'-'+m;p=root/tag
            if not existing:capture(runner,m,boots[m],image,label,[len(stream)//2],stream)
            original=list(reads(p));_,chosen=scan(p,table,original=True)
            loops=[r[4]>>8 for r in original if r[2]==0xd1a and r[8]==0x7ac3]
            if not loops or loops!=[4,3,2,1]*(len(loops)//4):raise ValueError((tag,'retail wait loop'))
            expected=[v[0] for v in chosen.values()];seen.update(expected)
            q=ROOT/'local/m04/witness-e4evtxow'/tag
            ids=[r[3] for r in struct.iter_unpack('<8I896s',(q/'probe.bin').read_bytes())]
            if len(expected)!=(25 if label=='auto' else 42) or any(not 1<=i<=len(keys) for i in ids) or [keys[i-1]['group'] for i in ids]!=[g for g in expected for _ in range(3)]:raise ValueError((tag,'group order',len(expected)))
            fixed=list(reads(ROOT/'local/m04/witness-g_adh39u'/f'{label}-fixed-{m}'))
            ref=confirmations(original,stream);actual=confirmations(fixed,stream)
            diff=next(((j+1,x[0]+1,y[0]+1) for j,(x,y) in enumerate(zip(ref,actual)) if x!=y),None)
            held=fixed;extended=stream
            if tag!='auto-sgb':
                held=list(reads(ROOT/'local/m04/witness-g_adh39u'/f'{label}-held-{m}'))
                extended=extend(stream,10061,5) if m=='dmg' else extend(stream,12101,3)
            if control(original)!=control(held) or ref!=confirmations(held,extended):raise ValueError((tag,'held controls'))
            print(tag,len(expected),'fixed first mismatch',diff,'manual',len(ref),len(actual))
        if seen!={k['group'] for k in keys}:raise ValueError('catalog')


if __name__=='__main__':run(*sys.argv[1:])
