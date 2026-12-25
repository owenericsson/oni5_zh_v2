"""Compare shared CPU boundaries, not transfer durations or input drift."""
from .original_check import ROOT,reads,scan,struct,json,Path,sys

PCS={0x7abe,0x18c1,0x18cb,0x1882,0x1771,0x1bae,0x17fe,0x1a59,0x1bd5,0x1be8,0x6e8b}
HZ={'dmg':4194304,'sgb':21477272//5}

def clock(path):
    rows=list(reads(path));ticks=[]
    for r,(f,pc,d) in zip(rows,struct.iter_unpack('<3I',(path/'phase-ticks.bin').read_bytes()),strict=True):
        t=f*70224+d
        if (f,pc)!=(r[0],r[2]) or (ticks and t<ticks[-1]):raise ValueError(('clock',path,f))
        ticks.append(t)
    return rows,ticks


def first_writes(data):
    # Audit markers: load, ready, release. $1777 follows the cadence delay.
    pos=stage=0
    first=None
    while pos<len(data):
        frame,addr,key,pc,_,_=struct.unpack_from('<6I',data,pos)
        pos+=24
        if not addr:
            pos+=2048
            if stage==0:group,begin=key,frame
            if key!=group:raise ValueError('audit group')
            if stage==2:
                if first is None:raise ValueError('missing first write')
                yield group,begin,first,frame
                first=None
            stage=(stage+1)%3
        elif stage==2 and first is None and addr>=0x9800 and pc==0x19fe:
            first=frame
    if stage or pos!=len(data):raise ValueError('audit truncation')


def measure(base,test,tag):
    table={(k['kind'],k['bank'],k['cursor']):k['group'] for k in json.loads((ROOT/'data/preload-keys.json').read_bytes())['keys']}
    _,chosen=scan(base,table,original=True)
    r,t=clock(base);s,u=clock(test)
    # The drawing hook replaces $1771. Pair by native glyph entry and
    # conservatively include the entire first completed reveal frame.
    drawn=(test/'ink.bin').exists()
    pcs=(PCS-{0x1771})|{0x176e} if drawn else PCS
    if drawn:
        display=list(first_writes((test/'audit.bin').read_bytes()))
        if len(display)!=len(chosen):raise ValueError('window count')
    def indices(rows):return [i for i,x in enumerate(rows) if x[2] in pcs]
    pairs=dict(zip(indices(r),indices(s),strict=True))
    for i,j in pairs.items():
        if (r[i][1:3],r[i][7:9],r[i][11])!=(s[j][1:3],s[j][7:9],s[j][11]):raise ValueError(('anchor',tag,i,r[i],s[j]))
    def after(i,*pcs):return next(k for k in range(i+1,len(r)) if r[k][2] in pcs)
    def before(i,*pcs):return next(k for k in range(i-1,-1,-1) if r[k][2] in pcs)
    def record(phase,a,b):
        x,y=pairs[a],pairs[b];delta=u[y]-u[x]-(t[b]-t[a]);model=tag.split('-')[1]
        return dict(tag=tag,group=name,phase=phase,pc=[hex(r[k][2]) for k in (a,b)],retail=[t[a],t[b]],cycle=[u[x],u[y]],frames=[s[x][0]-r[a][0],s[y][0]-r[b][0]],dots=delta,ms=delta*1000/HZ[model])
    exits=list(struct.iter_unpack('<7I2048s',(test/'cycle.bin').read_bytes()))
    probes=list(struct.iter_unpack('<8I896s',(test/'probe.bin').read_bytes()))
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    if len(probes)!=3*len(chosen):raise ValueError('load count')
    if len(chosen)!=(25 if tag.startswith('auto') else 42):raise ValueError(tag)
    pending=None
    for (i,(name,*_)),entry,done in zip(chosen.items(),exits[::2],exits[1::2],strict=True):
        a=before(i,0x7abe,0x18c1);b=after(i,0x176e if drawn else 0x1771)
        if pending is not None:a=min(a,pending)
        load,ready,release=probes[:3];del probes[:3]
        row=record('page' if pending is not None else 'open',a,b)
        if drawn:
            key,begin,first,end=display.pop(0)
            if key!=load[3] or begin!=load[0] or not ready[0]<=first<=end:
                raise ValueError(('display',tag,name))
            stop=(first+1)*70224
            row['dots']+=stop-row['cycle'][1]
            row['cycle'][1]=stop
            row['frames'][1]=first+1-r[b][0]
            row['ms']=row['dots']*1000/HZ[tag.split('-')[1]]
            row['upper_bound']='first $19FE write frame end vs native glyph entry'
        if not (1<=load[3]<=len(keys) and keys[load[3]-1]['group']==name and release[:2]==done[:2] and
                u[pairs[a]]<=load[0]*70224+load[1]<ready[0]*70224+ready[1]<=row['cycle'][1]):raise ValueError(('load',tag,name))
        yield row
        z=after(b,0x17fe,0x1a59,0x1bd5);kind=r[z][2];pending=None
        start=z if kind==0x1bd5 else before(z,0x1bae)
        end=after(z,0x1be8) if kind==0x1bd5 else z
        if entry[2]!=(0x1bd8 if kind==0x1bd5 else kind) or not u[pairs[start]]<=entry[0]*70224+entry[1]<done[0]*70224+done[1]<=u[pairs[end]]:raise ValueError(('restore',tag,name))
        if kind==0x1bd5:
            yield record('exit',before(z,0x18cb,0x1882),after(z,0x6e8b))
        else:pending=start
    if pending is not None:raise ValueError('unpaired release')


def run(base,test):
    rows=[x for m in HZ for label in ('east','west','auto') for tag in [label+'-'+m] for x in measure(Path(base)/tag,Path(test)/tag,tag)]
    for m in HZ:
        for phase in ('open','page','exit'):
            part=[x for x in rows if x['tag'].endswith(m) and x['phase']==phase]
            print(m,phase,len(part),max(part,key=lambda x:x['ms']))
    path=Path(test)/('phase-write.json' if 'upper_bound' in rows[0] else 'phase-ready.json')
    if path.exists():
        if json.loads(path.read_bytes())!=rows:raise ValueError('changed measurements')
    else:
        with path.open('x') as out:json.dump(rows,out)
    if any(x['ms']>(200 if x['phase']=='open' else 150) for x in rows):raise ValueError('cap')

if __name__=='__main__':run(*sys.argv[1:])
