"""Separate shared 12px glyphs without modifying previously exposed tiles."""
from dataclasses import replace


class Tick(bytes):
    def __new__(cls, refs=b'', mask=(), extra=False):
        obj=super().__new__(cls,refs)
        obj.mask=tuple(mask)
        obj.extra=extra
        return obj


def split(events):
    for record,lines in events:
        output=[];last=None
        for group,y,ticks in lines:
            if last!=group.key:
                seen=set();patterns=list(group.patterns);last=group.key;count=0
            glyphs=[]
            for refs in ticks:
                if not refs:continue
                if len(refs) not in (4,6):raise ValueError(group.key)
                first=list(refs[:4]);mask=[]
                for j,ref in enumerate(first):
                    if len(refs)==6 and j>=2 and any(b&15 for b in patterns[ref]):
                        if ref in seen:
                            first[j]=len(patterns);patterns.append(patterns[ref])
                        mask.append(j)
                    seen.add(first[j])
                glyphs.append(Tick(first,mask))
                if len(refs)==6:
                    glyphs.append(Tick(refs[4:]));seen.update(refs[4:])
            n=max(len(ticks),len(glyphs));count+=n
            if count>55 or n>len(ticks)+1 or not glyphs:raise ValueError(group.key)
            row=[Tick() for _ in range(n)]
            for i,t in enumerate(glyphs):row[i*n//len(glyphs)]=t
            # A masked tile must be completed immediately before its second glyph.
            for i,t in enumerate(row):
                if len(t)==2:
                    j=i-1
                    while not row[j]:j-=1
                    row[j+1],row[i]=row[i],row[j+1]
            if n>len(ticks):row[-1].extra=True
            output.append((replace(group,patterns=tuple(patterns)),y,row))
        yield record,output
