"""Differential LCD oracle: only the instrumented twin inverts glyph writes."""
import json
import mmap
import sys
from pathlib import Path
from .display_check import images, windows, crop, ROOT

layout=json.loads((ROOT/'data/glyph-display.json').read_bytes())
TOP=set(layout['upper_groups'])
BOTTOM=set(layout['lower_groups'])
if TOP & BOTTOM or TOP | BOTTOM != set(range(1,43)):raise ValueError('group layout')
SIZE=160*144


def outside(frame,y):
    return frame[:160*y+8]+frame[160*(y+48)-8:]+b''.join(
        frame[i-8:i+8] for i in range(160*(y+1),160*(y+48),160))


def check(p,q,expected):
    for name in ('audit.bin','transfer.bin','phase-ticks.bin','cycle.bin'):
        if (p/name).read_bytes()!=(q/name).read_bytes():raise ValueError((p,name))
    with (p/'ink.bin').open('rb') as fp,(q/'ink.bin').open('rb') as fq, \
            mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as a, \
            mmap.mmap(fq.fileno(),0,access=mmap.ACCESS_READ) as z:
        if len(a)!=len(z) or len(a)%SIZE:raise ValueError('length')
        intervals=list(windows(p));issues=[];prev=3300
        if len(intervals)!=(25 if p.name.startswith('auto') else 42):raise ValueError('coverage')
        for n,b,starts,t,e in intervals:
            y=8 if n in TOP else 88
            closed=False;seen=False;errors={}
            if b<prev-1 or t>=e:raise ValueError('interval')
            if (e-3299)*SIZE>len(a):raise ValueError('truncated')
            if crop(a,t+1,y)!=expected[n][-1]:errors['wrong position']=t+1
            for f in range(prev,e+1):
                off=(f-3300)*SIZE
                actual=a[off:off+SIZE];twin=z[off:off+SIZE]
                if actual!=twin:
                    if f<b or closed or outside(actual,y)!=outside(twin,y):errors.setdefault('leak',f)
                    if f>=t+1 and crop(a,f,y)!=expected[n][-1]:errors.setdefault('partial exit',f)
                    seen=True
                elif f>t+1:closed=True
                elif seen:errors.setdefault('blank',f)
            if not seen or not closed:errors['life']=e
            if errors:issues.append((n,errors))
            prev=e+1
        start=(prev-3300)*SIZE
        if a[start:]!=z[start:]:raise ValueError('tail')
        print(p.name,len(a)//SIZE,len(intervals),len(issues),issues[:6])
        return not issues


if __name__=='__main__':
    orig,twin=map(Path,sys.argv[1:]);expected=images()
    if not all([check(orig/f'{l}-{m}',twin/f'{l}-{m}',expected)
                for m in ('dmg','sgb') for l in ('east','west','auto')]):sys.exit(1)
