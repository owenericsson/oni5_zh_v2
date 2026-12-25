"""Check pulse ownership and enumerate first reads after the 17 wait deltas."""
import struct,sys
from collections import Counter
from .wait_budget import Path,reads,route_input,batch,inspect


def pulses(path,keys):
    rows=list(reads(path));out=[];last=0
    for i,x in enumerate(rows):
        if x[2]==0x186a:entry=x[0]
        if x[2]!=0x18cb:continue
        end=x[0];f=max(k for k in range(end-12,end) if keys[k-1] and not keys[k])-5
        if not (last<f and keys[f-2:f+5]==bytes([0]+[16]*6) and entry<f and end-f in (7,8) and rows[i-1][2]==0x18c9):raise ValueError((path,f,entry,end))
        out.append((x[11],f,entry));last=end
    return rows,out


def run(root):
    count=Counter();pcset=Counter()
    for m in ('dmg','sgb'):
        for label,route in batch['routes'].items():
            tag=label+'-'+m;paths=[Path(root)/(str(j)+tag) for j in (0,1)]
            keys=route_input(route,m)[::2];rows,events=zip(*(pulses(p,keys) for p in paths))
            for a,b in zip(*events,strict=True):
                if a[0]!=b[0]:raise ValueError('cursor')
                if a[1]==b[1]:count['same']+=1;continue
                j=int(b[1]>a[1]);f=min(a[1],b[1]);late=(a,b)[j]
                if late[1]!=f+40 or late[2]<f:raise ValueError((tag,a,b))
                sample=[x for x in rows[j] if f<=x[0]<=min(f+5,late[2])]
                if any(x[2]==0x1915 and x[3]>>8==1 for x in sample):count['speed']+=1
                elif any(x[2]==0x176e for x in sample):count['drawing']+=1
                else:raise ValueError((tag,f))
            blocks=inspect(tag);size=16811+(92160 if m=='dmg' else 229376);mem=[]
            for j,p in enumerate(paths):
                data=(p/'frames.bin').read_bytes();k=0;states=[]
                for pair in blocks:
                    k+=pair[j][2]+4;z=(k-1)*size;states.append(data[z+8619:z+16811])
                if len(data)!=(k+1)*size+8196:raise ValueError('snapshot')
                mem.append(states)
            external=[]
            for j,p in enumerate(paths):
                pending=[];external.append([])
                for pair,(a,b) in zip(blocks,zip(*mem),strict=True):
                    _,f,n,*_=pair[j];pending.append((f+n+2,{0xc000+i for i,(x,y) in enumerate(zip(a,b)) if x!=y and i>>8 in (20,31)}))
                for f,d,k,v,pc,sp in struct.iter_unpack('<6I',(p/'state-bus.bin').read_bytes()):
                    if k>>8==0xf4:k-=8192
                    if k>>8==0xd4 and not 0x2700<=pc<0x3000:external[j].append((pc,k,v))
                    for end,ds in pending:
                        if f<=end or k not in ds:continue
                        ds.remove(k)
                        if v<256:
                            pcset[k>>8,pc]+=1
                            if k>>8==0xdf:
                                if k==sp-1 and pc in (0x52f,*range(0xd43,0xd48),0xea5,0xea6,0xfd4,0xfd5,0x1a7a,0x1b39,0x1b3a,0x1b3b,0x1bba,0x1bbb):count['pop/ret']+=1
                                elif j==1 and (pc,k-sp) in ((0x4109,14),(0x793f,14),(0x7c06,18),(0x7c14,19)):count['guard']+=1
                                else:raise ValueError((tag,j,hex(pc),k-sp))
                            elif not 0x2800<=pc<0x3000:raise ValueError('external first read')
                count['untouched']+=sum(len(ds) for _,ds in pending)
            if not external[0] or external[0]!=external[1]:raise ValueError((tag,'driver boundary'))
            count['external']+=len(external[0])
    print(count)
    print('D4 first reads',sum(v for (k,_),v in pcset.items() if k==0xd4))
    if count['same']+count['speed']+count['drawing']!=250:raise ValueError('coverage')

if __name__=='__main__':run(sys.argv[1])
