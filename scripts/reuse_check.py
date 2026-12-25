"""Screen handoff candidates. Matching endpoint bytes do not prove safe residency."""
from collections import Counter
from pathlib import Path
import json,struct,sys
from .transfer_check import ROOT,plans


def overlap(old,new,restored,incoming):
    shared=old.keys() & new.keys()
    changed={i for i in shared if restored[i:i+16]!=incoming[i:i+16]}
    identical={i for i in shared if old[i]==new[i]}
    return len(shared),len(changed),len(identical-changed)


def run(root):
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    plan={}
    for i,rows in plans(keys).items():
        data=dict(rows)
        plan[i]={o:bytes(data[j] for j in range(o,o+16)) for o in data if not o%16}
    counts=Counter()
    for model in ('dmg','sgb'):
        for label in ('east','west','auto'):
            p=Path(root)/(label+'-'+model)
            samples=list(struct.iter_unpack('<8I896s',(p/'probe.bin').read_bytes()))
            exits=list(struct.iter_unpack('<7I2048s',(p/'cycle.bin').read_bytes()))[::2]
            for i,e in enumerate(exits):
                if e[2]==0x1bd8:continue
                a,b,c,n=samples[3*i:3*i+4]
                old,new=plan[a[3]],plan[n[3]]
                shared,diff,same=overlap(old,new,c[-1],n[-1])
                counts.update(pages=1,queued=int(bool(e[4])),slots=len(old),shared=shared,changed=diff,affected=int(bool(diff)),same=same)
                if label=='east' and 11620<e[0]<11680:print(model,len(old),len(new),shared,diff,same,e[4])
    if counts['pages']!=136:raise ValueError(counts)
    print(counts)

if __name__=='__main__':run(*sys.argv[1:])
