"""Local SM83 hook witnesses on replay, never write game memory."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from .route import ROOT, compile_runner, load_inputs, inputs, check_log


def build_runner():
    cfg, cache, archive, boots, rom = load_inputs()
    dest = Path(tempfile.mkdtemp(prefix='witness-',dir=ROOT/'local/m04'))
    print(dest.relative_to(ROOT),flush=True)
    return compile_runner(dest,archive,cfg['sameboy'],prototype=True), boots,rom


def record(runner, model, boot, rom, key, limit=33620, idle_tail=0):
    case = json.loads((ROOT/'tests/route.json').read_bytes())
    stream, marks = inputs(case['new'],case['wait_before'].get(model,{}))
    stream = stream[:2*limit]
    stream += bytes(2*idle_tail)
    path = runner.parent/(key+'-'+model)
    path.mkdir()
    env = dict(os.environ)
    env.pop('ONI_EXPAND',None)
    if len(rom)==524288:
        env['ONI_EXPAND']='yes'
    result = subprocess.run([runner,model,str(len(stream)//2),'route'],cwd=path,env=env,
                            input=boot+rom+bytes(4)+stream,capture_output=True,check=True,timeout=180)
    check_log(model,result.stderr)
    (path/'samples.bin').write_bytes(result.stdout)
    print(path.relative_to(ROOT),flush=True)
    return path


def reads(path):
    return struct.iter_unpack('<15H',(path/'observations.bin').read_bytes())


def check_gateway(path, model):
    source, candidate = [path/(k+'-'+model) for k in ('source','gateway')]
    original, forwarded = [list(reads(d)) for d in (source,candidate)]
    entries = [t for t in forwarded if t[2]==0x61 and t[8]==0x6e8b]
    switches = [t for t in forwarded if t[2]==0x2055 and t[9]==16]
    if len(entries)!=40 or len(switches)!=40:
        raise ValueError('missing expansion calls')
    for pc in (0x6e88,0x16f0,0x6e8b):
        first,second = [[t for t in trace if t[2]==pc] for trace in (original,forwarded)]
        if len(first)!=40 or len(second)!=40:
            raise ValueError('event count')
        for i,(a,b) in enumerate(zip(first,second)):
            # The extra instructions may move the beam within the same frame.
            if a[:13]+a[14:]!=b[:13]+b[14:]:
                raise ValueError(f'{model}/{pc:04x}/{i}: contract changed')
            if pc==0x16f0:
                t = entries[i]
                if t[:2]+t[3:13]+t[14:]!=b[:2]+b[3:13]+b[14:] or t[8]!=0x6e8b:
                    raise ValueError('unbalanced gateway')
    a,b = [(d/'samples.bin').read_bytes() for d in (source,candidate)]
    size = 16811+4*(160*144 if model=='dmg' else 256*224)
    if len(a)!=39*size+8196 or len(a)!=len(b) or a[-8196:]!=b[-8196:]:
        raise ValueError('sample count or battery mismatch')
    for i in range(39):
        for start,stop in [(0,8352),(16811,size)]:
            if a[i*size+start:i*size+stop]!=b[i*size+start:i*size+stop]:
                raise ValueError(f'{model}/{i}: VRAM, OAM or pixels changed')
    print(model,'PASS: 40 event contracts, 39 anchors, battery')


if __name__=='__main__':
    runner,boots,rom=build_runner()
    for m in boots:
        record(runner,m,boots[m],rom,'source')
        if len(sys.argv)>1:
            record(runner,m,boots[m],Path(sys.argv[1]).read_bytes(),'gateway')
            check_gateway(runner.parent,m)
