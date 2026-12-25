"""Verify masked planes, completions, ordered map writes and restoration."""
import struct, sys
from .batch_check import ROOT,run,expected,audit,compile_ticks
from .glyph_ticks import split
from .handoff import windows


def schedules(keys):
    events=list(split(compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip')))
    free={}
    for f in (ROOT/'local/m04/witness-z30hfre8').glob('*/handoff.bin'):
        for name,_,_,slots in windows(f.parent,keys):free.setdefault(name,set(slots)).intersection_update(slots)
    idx={k['group']:i for i,k in enumerate(keys,1)}
    plans={};finish={}
    for _,lines in events:
        for g,y,row in lines:
            n=idx[g.key]
            if n not in plans:
                plans[n]=[];finish[n]=[];seen=set();slots=iter(sorted(free[g.key]))
            for refs in row:
                for j,ref in enumerate(refs):
                    if ref in seen:continue
                    seen.add(ref);base=16*(next(slots)-128)
                    for i,v in enumerate(g.patterns[ref]):
                        if j in refs.mask:finish[n].append((base+i,v));v&=240
                        plans[n].append((base+i,v))
    return plans,finish,expected(keys,plans,events)


def verify(p,pcs,plans,finish,rows):
    ids,*stats=audit((p/'audit.bin').read_bytes(),rows,plans,pcs)
    transfers=iter(struct.iter_unpack('<6H',(p/'transfer.bin').read_bytes()))
    samples=iter(struct.iter_unpack('<8I896s',(p/'probe.bin').read_bytes()))
    for n in ids:
        a,b,c=[next(samples) for _ in range(3)]
        if [r[2] for r in (a,b,c)]!=pcs[:3] or any(r[3]!=n or not r[6] for r in (a,b,c)):raise ValueError(('stage',n))
        image=bytearray(a[-1])
        for phase,plan in [(1,plans[n]),(2,finish[n]),(2,[(o,a[-1][o]) for o,_ in plans[n]])]:
            for o,v in plan:
                t=next(transfers)
                if t[:2]!=(n,phase) or not pcs[3]<=t[2]<pcs[4] or t[3:]!=(0x8800+o,v,0):raise ValueError(('write',n,phase,o,v,t))
                image[o]=v
            if phase==1 and image!=b[-1]:raise ValueError(('load',n))
        if image!=c[-1] or image!=a[-1]:raise ValueError(('restore',n))
    if next(samples,None) or next(transfers,None):raise ValueError('extra')
    return ids,stats


def prefix(p,m,normal=False):
    n,w,x,y=(108971,160,8,8) if m=='dmg' else (246187,256,56,48)
    data=(p/'frames.bin').read_bytes()
    ref=(ROOT/f'local/m04/witness-fdhw7arp/draw-{m}/frames.bin').read_bytes()[90*n:91*n]
    def cell(frame,j):
        start=16811+((y+16*(j>=2))*w+x+12*(j if j<2 else j-2))*4
        return b''.join(frame[start+i*w*4:start+i*w*4+48] for i in range(16))
    last=0;changes=[]
    for i in range(56):
        frame=data[i*n:(i+1)*n]
        state=''.join('Y' if cell(frame,j)==cell(ref,j) else '-' if cell(frame,j)==cell(data,j) else '?' for j in range(7))
        k=state.count('Y')
        if k<last or state!='Y'*k+'-'*(7-k):raise ValueError((i+9125,state))
        if k!=last:changes.append((i+9125,k))
        last=k
    if last!=7:raise ValueError('incomplete prefix')
    if normal:
        from .phase_check import clock
        controls=[(v[2],v[11]) for v in clock(p)[0] if v[2] in (0x18cb,0x6e8b)]
        if len(changes)!=7 or controls[-2:]!=[(0x18cb,0x3417),(0x6e8b,0x3417)]:raise ValueError('normal pace')
    elif data[45*n+16811:46*n]!=ref[16811:]:raise ValueError('stable frame')
    print(m,'prefix',changes)


if __name__=='__main__':
    if sys.argv[1:2]==['--normal']:
        root=ROOT/sys.argv[2] if len(sys.argv)>2 else run(glyph=True,normal=True)[0]
        for m in ('dmg','sgb'):prefix(root/f'east-{m}',m,True)
        sys.exit(0)
    root,keys,_,pcs=run(*(a for a in sys.argv[1:] if a!='--extend'),glyph=True,align='--extend' in sys.argv)
    plans,finish,rows=schedules(keys)
    errors=[];seen={'dmg':set(),'sgb':set()}
    for m in seen:
        for l in ('east','west','auto'):
            p=root/f'{l}-{m}'
            try:
                ids,stats=verify(p,pcs,plans,finish,rows)
                if l=='east':prefix(p,m)
                print(p.name,len(ids),stats)
                seen[m].update(ids)
                ref=[name for name,*_ in windows(ROOT/'local/m04/witness-z30hfre8'/p.name,keys)]
                if [keys[n-1]['group'] for n in ids]!=ref:raise ValueError('order')
            except ValueError as exc:errors.append((p.name,str(exc)))
    print('groups', {m:len(ids) for m,ids in seen.items()})
    if errors or any(len(v)!=42 for v in seen.values()):raise ValueError(errors)
