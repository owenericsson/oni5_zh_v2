"""Measure transfer-loop timing on separate HALT-state copies."""
import os,struct,tempfile
from pathlib import Path
from .tile_bench import ROOT,link,vectors
from .slot_window import run


def capture():
    with tempfile.TemporaryDirectory(dir=ROOT/'local/m04') as tmp:
        p=Path(tmp);data=vectors()
        (p/'stream.bin').write_bytes(b''.join(struct.pack('<H',0x8800+16*i)+data[i*8:i*8+8] for i in range(56)))
        rom,syms=link(p,'batch_bench.asm')
        payload=p/'sample.bin'
        payload.write_bytes(struct.pack('<I',syms['BatchStep'])+rom[0x150:0x350]+rom[0x4000:0x4230])
        os.environ.update(ONI_SHADOW=str(payload),ONI_HANDOFF='1',ONI_HALT_WATCH='1',ONI_HALT_LOAD='1',ONI_CLOCK='1',ONI_TAIL='1')
        run()


def capacity(budget,costs,cost,guard):
    if cost<=0 or guard<0 or budget<0:raise ValueError('invalid budget')
    if len(costs)!=56:raise ValueError('record width')
    done=[x for x in costs if x]
    if list(costs[:len(done)])!=sorted(set(done)) or any(x<0 for x in done):raise ValueError('timing order')
    return min(max(0,(budget-guard)//cost),sum(x+guard<=budget for x in done))


def ceilings(path,cost,guard=456):
    from .clock_floor import floor
    if guard<456:raise ValueError('minimum reserve')
    result=[{},{}]
    loads=struct.iter_unpack('<3I12s160s',(path/'halt-load.bin').read_bytes())
    rows=struct.iter_unpack('<58I',(path/'shadow.bin').read_bytes())
    for row,(f,d,tail,regs,_) in zip(rows,loads,strict=True):
        t=f*70224+d
        if row[:2]!=(f,d) or t in result[tail]:raise ValueError('clock alignment')
        div,tima,tac,ie=regs[7:11]
        budget=floor(0xd3d|(div<<16),tima|(tac<<8)|(regs[4]<<16)|(ie<<24))
        n=capacity(budget,row[2:],cost,guard)
        # Downstream screen and exit_cost subtract 456 from every segment.
        result[tail][t]=t+min(budget,n*cost+456)
    return result


def summarize(root,reference):
    from .clock_floor import floor
    groups=[[],[]]
    for m in ('dmg','sgb'):
        for r in ('east','west','auto'):
            p=root/f'{r}-{m}'
            loads=(p/'halt-load.bin').read_bytes()
            if loads!=(reference/p.name/'halt-load.bin').read_bytes():raise ValueError('source drift')
            rows=struct.iter_unpack('<58I',(p/'shadow.bin').read_bytes())
            for row,(f,d,tail,regs,_) in zip(rows,struct.iter_unpack('<3I12s160s',loads),strict=True):
                if row[:2]!=(f,d):raise ValueError('clock')
                div,tima,tac,ie=regs[7:11]
                budget=floor(0xd3d|(div<<16),tima|(tac<<8)|(regs[4]<<16)|(ie<<24))
                costs=[x for x in row[2:] if x]
                if list(row[2:2+len(costs)])!=sorted(set(costs)):raise ValueError('timing order')
                want=min(56,max(0,(budget-456)//1024))
                groups[tail].append((want,len(costs),max([0]+[v-1024*i for i,v in enumerate(costs,1)])))
    for name,group in zip(('draw','exit'),groups):
        print(name,len(group),'complete tiles',sum(n for _,n,_ in group),'short windows',sum(w>n for w,n,_ in group),'peak excess',max(x for _,_,x in group))


if __name__=='__main__':
    import sys
    if len(sys.argv)==1:capture()
    else:summarize(*map(Path,sys.argv[1:]))
