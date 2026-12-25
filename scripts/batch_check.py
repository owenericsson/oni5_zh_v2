"""Trace all translated ticks, including ticks which must not draw anything."""
from .transfer_check import ROOT, plans, check, build_runner, capture, route_input, sha256, compile_ticks
import json, os, struct, sys
from pathlib import Path


def expected(keys,plan,events=None):
    ids={k['group']:i for i,k in enumerate(keys,1)}
    out={}
    if events is None:events=compile_ticks(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip')
    for _,lines in events:
        for g,y,ticks in lines:
            n=ids[g.key]
            if n not in out:
                out[n]=[]
                tiles={}
                free=iter(sorted({128+o//16 for o,_ in plan[n]}))
            x=0
            for col,refs in enumerate(ticks):
                stores=[]
                for i,ref in enumerate(refs):
                    if ref not in tiles:tiles[ref]=next(free)
                    stores.append((32*(y-1+i%2)+x,tiles[ref]))
                    x+=i%2
                if getattr(refs,'extra',False):
                    out[n][-1][1].extend(stores)
                else:out[n].append((256*y+col,stores))
    if len(out)!=42:raise ValueError('groups')
    return out


def audit(data,schedules,plan,pcs):
    pos=stage=direct=copies=ticks=moved=0
    ids=[]
    while pos<len(data):
        frame,addr,val,pc,src,col=struct.unpack_from('<6I',data,pos);pos+=24
        if addr==0:
            image=data[pos:pos+2048];pos+=2048
            if pc!=pcs[stage]:raise ValueError(('anchor',frame,pc))
            if stage==0:
                n=val;ids.append(n);cells=bytearray(image);i=0;stores=[];origin=None
                slots={128+off//16 for off,_ in plan[n]}
            if val!=n or cells!=image or slots.intersection(image):raise ValueError(('map',frame,n))
            if any((src|(col<<32)) & (1<<(v-128)) for v in slots):raise ValueError(('OBJ',frame,n))
            if stage==2 and (stores or i!=len(schedules[n])):raise ValueError(('short',frame,n,i))
            if stage==2 and len(pcs)>6:
                target=72*(sum(de==0x500 for de,_ in schedules[n])>1)
                if moved!=target:raise ValueError(('scroll size',frame,n,moved,target))
                moved=0
            stage=(stage+1)%3
        elif addr==1:
            de,writes=schedules[n][i]
            expected=(i+1)%len(schedules[n])
            if pc==0x1777 and expected and len(pcs)>6:col&=127
            if stage!=2 or val!=n or src!=de or col!=expected or stores!=writes:
                raise ValueError(('tick',frame,n,i,src,de,col,stores,writes))
            i+=1;ticks+=1;stores=[]
        else:
            if not stage or not 0x9800<=addr<0xa000:raise ValueError(('address',frame,addr))
            if pc in pcs[6:]:
                row,x=divmod(moved,18)
                dest=(origin&~1023)|(((origin>>5)+row)%32<<5)|((origin+x)%32)
                source=(dest&~1023)|((dest+64)%1024)
                if (addr,src,val)!=(dest,source,cells[source-0x9800]):raise ValueError(('scroll geometry',frame,n,moved))
                moved+=1
            if val in slots:
                if stage!=2 or not (pc==0x19fe or (src and pc in pcs[6:])):raise ValueError(('reference',frame,n))
                if src:
                    if not 0x9800<=src<0xa000 or cells[src-0x9800]!=val:raise ValueError(('copy',frame,n))
                    copies+=1
                else:
                    if origin is None:origin=addr
                    if addr>>10!=origin>>10:raise ValueError(('map bank',frame,addr))
                    dy=((addr>>5)-(origin>>5))%32
                    stores.append((dy*32+(addr-origin)%32,val));direct+=1
            cells[addr-0x9800]=val
    if stage:raise ValueError(('incomplete',n,stage))
    return ids,ticks,direct,copies


def run(existing=None,align=False,glyph=False,normal=False):
    folder=ROOT/'roms/build'/('draw-glyph-c' if glyph else 'draw-batch-a')
    candidate=os.environ.get('ONI_GLYPH_TEST') if glyph else None
    if candidate:
        name,pinned=candidate.split(':')
        if not name.isalnum():raise ValueError('candidate')
        folder=ROOT/'roms/build'/('draw-glyph-'+name)
    s=json.loads((folder/'layout.json').read_bytes())['symbols']
    pcs=[s[k]-0x3c000 for k in ('ProbeGroup','ProbeReady','CycleDone','ProbeCopy','ProbeIndex','ResidentBoundary')]
    if 'FastRead' in s:
        os.environ['ONI_FAST']=f"{s['FastRead']-0x3c000},{s['FastWrite']-0x3c000}"
        pcs.append(s['FastWrite']-0x3c000)
    keys=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    plan=plans(keys)
    if not existing:
        image=(folder/'prototype.gb').read_bytes()
        digest='f5bc0574ed02d7de37542f0e1e1386aee7a932b7d4cc76172d385756b0781c2f' if glyph else 'a607deabc29ec2875f0b488ff492b8e2b915bc9c5bf64437a695e6fd030eb28d'
        if sha256(image).hexdigest()!=(pinned if candidate else digest):raise ValueError('image')
        if os.environ.get('ONI_INVERSE'):
            os.environ['ONI_INVERSE_STOP']=str(s['RestoreStart']-0x3c000)
        os.environ.update(ONI_CYCLE=str(pcs[5]),ONI_RESULT_PC=str(pcs[0]),ONI_PROBE_PC=f'{pcs[1]},{pcs[2]}',ONI_TRANSFER='1',ONI_AUDIT='1',ONI_BATCH_AUDIT='1',ONI_PHASE_TICKS='1',ONI_INPUT_EDGES='1')
        runner,boots,_=build_runner();root=runner.parent
        routes=json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']
        for model in ('dmg','sgb'):
            for label in (('east',) if normal else ('east','west','auto')):
                stream=route_input(routes[label],model)
                if normal:
                    buf=bytearray(stream[:9250*2])
                    pulse=buf[9140*2:9146*2]
                    if not any(pulse):raise ValueError('missing A')
                    buf[9140*2:]=bytes(220)
                    buf[9200*2:9206*2]=pulse
                    stream=bytes(buf)
                elif glyph and align:
                    buf=bytearray(stream)
                    start=15061 if label!='auto' else (11621 if model=='dmg' else 11661)
                    stop=(15261 if 'FastRead' in s else 15141) if label!='auto' else 11861
                    if label!='auto':buf[15400*2:15400*2]=bytes(320*2)
                    for f in range(start+40,stop+1,40):
                        i=(f-1)*2
                        if any(buf[i:i+12]):raise ValueError('input overlap')
                        buf[i:i+12]=buf[i-80:i-68]
                    stream=bytes(buf)
                elif align and (label,model)==('auto','dmg'):
                    from .transfer_check import shift_pulse
                    stream=shift_pulse(shift_pulse(stream,9261,2),10061,5)
                frames=[8700,8910,9070,9170,9290] if label=='east' else []
                if glyph and label=='east':frames=list(range(9125,9181))
                capture(runner,model,boots[model],image,label,frames+[len(stream)//2],stream)
    else:root=Path(existing)
    return root,keys,plan,pcs


if __name__=='__main__':
    root,keys,plan,pcs=run(*(v for v in sys.argv[1:] if v!='--align'),align='--align' in sys.argv)
    schedules=expected(keys,plan)
    errors=[];seen={'dmg':set(),'sgb':set()};total=0
    for p in sorted(root.glob('*/audit.bin')):
        try:
            ids,*stats=audit(p.read_bytes(),schedules,plan,pcs)
            print(p.parent.name,len(ids),len(set(ids)),stats)
            if [keys[n-1]['group'] for n in ids]!=check(p.parent,keys,plan,pcs,True):raise ValueError('order')
            seen[p.parent.name.split('-')[1]].update(ids);total+=len(ids)
        except ValueError as err:errors.append((p.parent.name,str(err)))
    if errors or total!=218 or any(len(v)!=42 for v in seen.values()):raise ValueError((errors,total))
    print('verified',total)
