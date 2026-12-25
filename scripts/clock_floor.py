"""Bound interrupt-free dots from HALT-entry registers, not future vectors."""
from .live_slots import START,events


def floor(entry,clock):
    if entry&65535!=0xd3d or clock>>24!=5 or (clock>>8)&255!=252:
        raise ValueError('unexpected clock or IE')
    ly=(clock>>16)&255
    if ly>153:raise ValueError('invalid LY')
    timer=(255-(clock&255))*1024+(3-((entry>>16)&3))*256
    video=((143-ly)%154)*456
    return min(timer,video)


def bounds(folder):
    result={};vectors={}
    for rows in events(folder):
        start=None
        for t,pc,j,v in rows:
            if pc==START+2:
                if start is not None:raise ValueError('nested HALT')
                start=t;limit=floor(j,v)
            if pc==START+3:
                if start is None or j not in (64,80) or t-start<limit:raise ValueError(('unsafe',start,t,j,limit))
                result[start]=start+limit
                vectors.setdefault(j,[]).append(t-start-limit)
                start=None
        if start is not None:raise ValueError('open HALT')
    print(folder.name,{hex(j):(len(v),min(v),max(v)) for j,v in vectors.items()})
    return result
