"""Compare map button dispatch and contiguous non-dialogue delay loops."""
from itertools import groupby
from .phase_check import clock,measure,HZ,Path,sys


def loops(r,t):
    for pc,group in groupby((i for i,x in enumerate(r) if x[2]==0xd1a),lambda i:r[i][8]):
        ids=list(group)
        if pc not in (0x6d83,0x7bc9):continue
        if any(r[i][1]!=0x21 for i in ids):raise ValueError('loop bank')
        a,b=ids[0],ids[-1]
        yield (pc,len(ids),r[a][7]),r[a][0],r[b][0]-r[a][0],t[a],t[b]


def polls(r,t):
    first=True;edges=[];starts=[]
    for i,x in enumerate(r):
        if x[1]!=0x21:continue
        if x[2]==0x6e8b:first=True
        if x[2]==0x6126:
            if first:starts.append(i)
            first=False
            if x[3]>>8:edges.append((x[0],x[3]>>8))
        if x[2]==0x612d:
            if not edges or edges[-1]!=(x[0],x[3]>>8):raise ValueError('dispatch')
            first=True
    if edges!=[(x[0],x[3]>>8) for x in r if x[1:3]==(0x21,0x612d)]:raise ValueError('missing dispatch')
    return edges,starts


def check(base,test,tag):
    r,t=clock(base);s,u=clock(test);phases=list(measure(base,test,tag))
    a,p=polls(r,t);b,q=polls(s,u)
    if a!=b or len(a)!={'east':5,'west':7,'auto':0}[tag.split('-')[0]]:raise ValueError((tag,a,b))
    returns=[];entry=[]
    for i,j in zip(p,q,strict=True):
        entry.append(s[j][0]-r[i][0])
        for x in phases:
            if x['phase']!='exit':continue
            if 0<t[i]-x['retail'][1]<3*70224:
                tail=u[j]-x['cycle'][1];old=t[i]-x['retail'][1]
                if not 0<tail<3*70224:raise ValueError('map handback')
                returns.append((x['group'],tail-old,x['dots']+tail-old))
    if len(returns)!=(0 if tag.startswith('auto') else 2):raise ValueError((tag,returns))
    differences=[];count=0
    for x,y in zip(loops(r,t),loops(s,u),strict=True):
        if x[0]!=y[0]:raise ValueError((tag,x,y))
        if any(z[k][0]<w[4] and z[k][1]>w[3] for z in phases for k,w in [('retail',x),('cycle',y)]):continue
        count+=1
        if x[2]!=y[2]:differences.append((hex(x[0][0]),x[1],y[1],y[2]-x[2],y[4]-y[3]-x[4]+x[3]))
    print(tag,len(a),entry,returns,count,differences)
    return bool(differences)


def run(base,test):
    anomalies=[check(Path(base)/tag,Path(test)/tag,tag) for m in HZ for tag in ('east-'+m,'west-'+m,'auto-'+m)]
    if any(anomalies):raise ValueError(('non-target timing unresolved',sum(anomalies)))

if __name__=='__main__':run(*sys.argv[1:])
