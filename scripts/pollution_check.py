"""Replay map provenance and OAM unions over every borrowed lifetime."""
import json,struct,sys
from pathlib import Path
from .transfer_check import ROOT,plans,check


def audit(data,ids,plan,pcs):
    pos=stage=direct=copied=maps=0
    while pos<len(data):
        frame,addr,val,pc,src,col=struct.unpack_from('<6I',data,pos);pos+=24
        if not addr:
            image=data[pos:pos+2048];pos+=2048
            if len(image)!=2048 or stage>=3*len(ids) or val!=ids[stage//3] or pc!=pcs[stage%3]:raise ValueError(('anchor',frame,stage))
            if stage%3==0:
                cells=bytearray(image);slots={128+off//16 for off,_ in plan[val]};used=False
            elif image!=cells:raise ValueError(('map drift',frame))
            if slots.intersection(image):raise ValueError(('boundary',frame,val))
            if stage%3==2 and not used:raise ValueError(('no columns',val))
            mask=src|(col<<32)
            for slot in slots:
                if mask & (1<<(slot-128)):raise ValueError(('OBJ',frame,val,slot))
            stage+=1
        else:
            if not stage%3 or not 0x9800<=addr<0xa000:raise ValueError(('window',frame))
            if val in slots:
                if stage%3!=2 or pc!=0x19fe:raise ValueError(('unexpected reference',frame,pc,addr,val))
                if src and not col and 0x9800<=src<0xa000 and cells[src-0x9800]==val:
                    copied+=1
                elif not src and col in (1,2) and val==130-col:
                    direct+=1;used=True
                else:raise ValueError(('source',frame,addr,val,src,col))
            cells[addr-0x9800]=val;maps+=1
    if stage!=len(ids)*3:raise ValueError('short trace')
    return maps,direct,copied


def run(root):
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys'];plan=plans(keys)
    symbols=json.loads((ROOT/'roms/build/cycle-probe-a/layout.json').read_bytes())['symbols']
    pcs=[symbols[k]-0x3c000 for k in ('ProbeGroup','ProbeReady','CycleDone','ProbeCopy','ProbeIndex')]
    index={k['group']:i for i,k in enumerate(keys,1)};total=0
    for model in ('dmg','sgb'):
        for label in ('east','west','auto'):
            p=Path(root)/f'{label}-{model}'
            ids=[index[n] for n in check(p,keys,plan,pcs,True)]
            print(p.name,'maps/direct/scroll',audit((p/'audit.bin').read_bytes(),ids,plan,pcs));total+=len(ids)
    if total!=218:raise ValueError(total)


if __name__=='__main__':run(*sys.argv[1:])
