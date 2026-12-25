"""Assemble an isolated in-memory copy primitive and check every byte."""
from pathlib import Path
import subprocess,tempfile
from .cold_boot import compile_runner,load_inputs
from .prototype_build import ROOT,link
from .group_preload import compile_ticks


def vectors():
    tiles=sorted({tile for _,lines in compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip') for g,_,_ in lines for tile in g.patterns})
    if not tiles or any(len(t)!=16 or t[::2]!=t[1::2] for t in tiles):raise ValueError('planes')
    return b''.join(t[::2] for t in tiles)


def run():
    cfg,_,archive,_,_=load_inputs()
    with tempfile.TemporaryDirectory(dir=ROOT/'local/m04') as tmp:
        work=Path(tmp);data=vectors()
        (work/'vectors.bin').write_bytes(data)
        (work/'stream.bin').write_bytes(b''.join((0x8800+16*(i*17%56)).to_bytes(2,'little')+data[8*i:8*i+8] for i in range(len(data)//8)))
        runner=compile_runner(work,archive,cfg['sameboy'],bench=True)
        for row,(src,label) in enumerate((('tile_bench.asm','ExpandTile'),('row_bench.asm','RowBench'),('batch_bench.asm','BatchStep'),('batch_bench.asm','BatchStep'),('triple_bench.asm','BatchStep'),('triple_bench.asm','BatchStep'))):
            image,syms=link(work,src)
            for i,m in enumerate(('dmg','sgb')):
                raw=subprocess.check_output([runner,str(i),str(syms[label]),str(len(data)//8),str(row if row<4 else row-2)],input=image,cwd=work,timeout=30)
                costs=list(map(int,raw.splitlines()))
                if len(costs)*8!=len(data):raise ValueError('count')
                excess=max(sum(costs[i:i+n])-1024*n for i in range(len(costs)) for n in range(1,min(56,len(costs)-i)+1))
                print(label,m,row,len(costs),min(costs),max(costs),sum(costs)//len(costs),'over 1024',sum(x>1024 for x in costs),'batch excess',excess)


if __name__=='__main__':run()
