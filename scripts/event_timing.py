"""Measure native fetch, cursor publication and window waits, without ROM hooks."""
from collections import Counter
from pathlib import Path
import sys

from .event_keys import compile_ticks, key, reads, ROOT


def windows(rows,targets):
    for i,entry in enumerate(rows):
        if entry[2]!=0x6e88:
            continue
        frame,bank,_,_,_,_,_,sp,_,_,source,cursor = entry[:12]
        if i<3 or (bank,sp)!=(0x21,0xdfff) or [r[2] for r in rows[i-3:i]]!=[0x695d,0x2030,0x6960]:
            raise ValueError(f'{frame}: unknown fetch path')
        start,fetch,published = rows[i-3:i]
        if (start[10:12]!=(source,cursor-1) or fetch[10:12]!=start[10:12]
                or (fetch[1]&31,fetch[6])!=(source,0x4000+cursor-1)
                or published[3]>>8!=0x57 or published[10:12]!=entry[10:12]):
            raise ValueError(f'{frame}: unstable identity')
        points = []
        waits = 0
        for j in range(i+1,len(rows)):
            row = rows[j]
            pc = row[2]
            if pc in (0x6e8b,0x6e88):
                raise ValueError(f'{frame}: unexpected exit')
            if pc==0x1751:
                break
            if pc==0xd1a:
                waits += 1
            if pc in (0x16f0,0x1a08,0x16f3):
                if row[10:12]!=entry[10:12]:
                    raise ValueError(f'{frame}: borrowed before opening')
                points.append(pc)
        else:
            raise ValueError(f'{frame}: missing first tick')
        if points!=[0x16f0,0x1a08,0x16f3]:
            raise ValueError(f'{frame}: bad opening path')
        draw = next((rows[k] for k in range(j,len(rows)) if rows[k][2] in (0x176e,0x6e8b,0x6e88)),None)
        if not draw or draw[2]!=0x176e:
            raise ValueError(f'{frame}: missing first draw')
        yield ((source,cursor) in targets,frame-start[0],waits,row[0]-frame), (draw[10]!=source,draw[7])


def run(directory,original):
    keys = {key(r) for r,_ in compile_ticks(original,ROOT/'local/m04/fusion12.zip')}
    targets = {(k[0],int.from_bytes(k[1:],'little')) for k in keys}
    for model in ('dmg','sgb'):
        for route in ('east','west','auto'):
            path = directory/f'{route}-{model}'
            samples = list(windows(list(reads(path)),targets))
            counts = Counter(k for k,_ in samples)
            expect = (17,1) if route=='auto' else (31,4)
            if tuple(sum(n for k,n in counts.items() if k[0]==flag) for flag in (True,False))!=expect:
                raise ValueError(f'{path}: incomplete coverage')
            print(path.name,dict(counts),dict(Counter((changed,hex(sp)) for k,(changed,sp) in samples if k[0])))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
