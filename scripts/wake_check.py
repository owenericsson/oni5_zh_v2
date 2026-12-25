"""Reproduce timer/IF collisions and compare rendered output sequences."""
from .original_check import ROOT,os,sys,json,Path,build_runner,sha256,capture,route_input
from .phase_check import clock
from .transfer_check import shift_pulse


def run(existing=None):
    if existing:root=Path(existing)
    else:
        os.environ.update(ONI_PHASE_TICKS='1',ONI_WAIT_PHASE='1',ONI_INPUT_EDGES='1')
        runner,boots,rom=build_runner();root=runner.parent
        cycle=(ROOT/'roms/build/cycle-probe-a/prototype.gb').read_bytes()
        if sha256(cycle).hexdigest()!='33bf2c10b752c9257fb2015e75d58cb2b75f41c1ec5c6f705c01c4a2f56d6a31':raise ValueError('cycle')
    for m,f,start,n,count,pc in [('dmg',11889,10061,5,60,0x6d83),('sgb',12341,12101,3,32,0x7bc9)]:
        if not existing:
            s=route_input(json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']['east'],m)
            shifted=shift_pulse(s,start,n)
            swapped=os.getenv('ONI_SWAP_INPUT')=='1'
            if swapped and not os.getenv('ONI_STATE_BUS'):raise ValueError('swap requires state bus')
            for label,img,stream in ([('retail-shift',rom,shifted),('cycle-fixed',cycle,s)] if swapped else [('retail',rom,s),('cycle',cycle,shifted)]):
                capture(runner,m,boots[m],img,label,list(range(f-10,f+101))+([f+301] if os.getenv('ONI_STATE_BUS') else []),stream)
            if os.getenv('ONI_STATE_BUS'):continue
        shots=[]
        for label in ('retail','cycle'):
            p=root/(label+'-'+m);r,t=clock(p);data=(p/'frames.bin').read_bytes()
            size=16811+(92160 if m=='dmg' else 229376)
            if len(data)!=111*size+8196:raise ValueError('capture size')
            shots.append([data[i*size+16811:(i+1)*size] for i in range(111)])
            ids=[i for i,x in enumerate(r) if x[0]>=f and x[2]==0xd1a and x[8]==pc][:count]
            if len(ids)!=count:raise ValueError('loop')
            gaps=[]
            for i,j in zip(ids,ids[1:]):
                vectors=[k for k in range(i,j) if r[k][2]==0x40]
                if len(vectors)!=1 or r[vectors[0]][0]!=r[j][0]:raise ValueError('wake')
                if r[j][0]-r[i][0]==2:
                    frame=r[i][0]+1;gaps.append(frame)
                    k=next(k for k in range(i,j) if r[k][2]==0x314 and abs(t[k]-frame*70224)<100)
                    if r[k+1][2]!=0x316 or r[k+1][14]&1:raise ValueError('IF')
                    print(m,frame,t[k]-frame*70224,r[k][14]&1,t[k+1]-frame*70224)
            if gaps!=([] if label=='retail' else ([11917,11924] if m=='dmg' else [12351,12358])):raise ValueError(gaps)
        a,b=shots
        def changes(frames):return [(f-10+i,x) for i,x in enumerate(frames) if not i or frames[i-1]!=x]
        for (i,x),(j,y) in zip(changes(a),changes(b),strict=True):
            if x!=y:
                w=160 if m=='dmg' else 256
                pts=[(k//4%w,k//4//w) for k in range(0,len(x),4) if x[k:k+4]!=y[k:k+4]]
                print(m,i,j,len(pts),[(min(v),max(v)) for v in zip(*pts)])
        print(m,'last equal',a[-1]==b[-1],'diff',sum(x!=y for x,y in zip(a,b)))

if __name__=='__main__':run(*sys.argv[1:])
