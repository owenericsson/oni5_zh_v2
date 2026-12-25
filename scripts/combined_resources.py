"""Compare the compressed linked sample's transfers with the independent old link."""
from pathlib import Path
import sys
import tempfile

from .event_stream import encode, verify, compile_ticks, offsets, db
from .prototype_build import ROOT, SIZE, SAMPLE, assemble, link
from .prototype_resources import prepare


def expand(data, start, base=None, mono=False):
    rows = []
    p = start
    while data[p]:
        if base is not None:
            tile = data[p]-128
            if not 0 <= tile < 56:
                raise ValueError('invalid restore index')
            addr = 0x8800+16*tile
            offset = base+8*tile
            plane = data[offset:offset+8]
            p += 1
        else:
            addr = int.from_bytes(data[p:p+2],'big')
            length = data[p+2]
            if length != (8 if mono else 16):
                raise ValueError('bad transfer width')
            plane = data[p+3:p+3+length]
            p += 3+length
        if base is not None or mono:
            plane = bytes(c for c in plane for _ in range(2))
        if len(plane)!=16 or addr not in range(0x8800,0x8b80,16):
            raise ValueError('invalid tile')
        rows.append((addr,plane))
    return rows,p+1


def compare(old, new):
    a, x = old
    b, y = new
    count = 0
    for name in ('HeroOriginal','ScrollOriginal','ChoiceOriginal','ShortOriginal',
                 'HeroAll','ChoiceTiles',*(f'ScrollRow{i}' for i in range(5))):
        expected,_ = expand(a,x[name])
        base = y['BasePlanes'] if name.endswith('Original') else None
        got,end = expand(b,y[name],base,True)
        if expected != got:
            raise ValueError(f'{name}: changed transfer')
        if name.startswith('ScrollRow'):
            j = x[name+'Map']
            if end!=y[name+'Map'] or a[j:j+36]!=b[end:end+36]:
                raise ValueError(f'{name}: changed row')
        count += len(got)
    if a[x['ChoiceMaps']:x['ChoiceMaps']+12]!=b[y['ChoiceMaps']:y['ChoiceMaps']+12]:
        raise ValueError('changed choice')
    for name,rows in [('ShortMaps',3),('HeroMaps',2)]:
        for i in range(0,48*rows,8):
            p,q = x[name]+i,y[name]+i
            if a[p+2:p+8]!=b[q+2:q+8]:
                raise ValueError(f'{name}: changed columns')
            src,dst = (int.from_bytes(d[k:k+2],'little') for d,k in [(a,p),(b,q)])
            if name=='HeroMaps':
                if dst:
                    raise ValueError('unexpected extra hero load')
            elif src:
                before,_ = expand(a,SIZE+src-0x4000)
                after,_ = expand(b,SIZE+dst-0x4000)
                if before!=after:
                    raise ValueError('changed incremental batch')
                count += len(after)
            elif dst:
                raise ValueError('unexpected short load')
    return count


def fixed_gaps(symbols,limits=SAMPLE):
    """Half-open ROM0 gaps within approved fill regions, not inferred padding."""
    allowed,used = set(),set()
    for label,(start,stop,before) in limits.items():
        if start>=0x4000:
            continue
        end = symbols[label+'End']
        if symbols[label]!=start or not start<end<=stop:
            raise ValueError('bad fixed section: '+label)
        if before in ('ff','00'):
            allowed.update(range(start,stop))
        used.update(range(start,end))
    gaps = []
    for pos in sorted(allowed-used):
        if gaps and gaps[-1][1]==pos:
            gaps[-1] = gaps[-1][0],pos+1
        else:
            gaps.append((pos,pos+1))
    return gaps


def wait_source(rows):
    buckets = [[] for _ in range(256)]
    seen = set()
    for n,r in enumerate(rows,1):
        caller,bank = {0x7ac4:(0x7ac1,34),0x18c4:(0x18c4,33)}[r['caller']]
        cursor,sp = r['cursor'],r['sp']
        key = (cursor,r['text_bank'],bank,sp,caller)
        if r['bank'] != bank or key in seen or not (0<=cursor<=65535 and 0<=sp<=65535):
            raise ValueError('invalid wait key')
        seen.add(key)
        buckets[cursor&255].append(bytes([n,cursor>>8,r['text_bank'],bank-32,sp&255,sp>>8,caller&255,caller>>8]))
    if len(seen)!=42 or len({r['group'] for r in rows})!=42:
        raise ValueError('incomplete wait keys')
    lines=['WaitBuckets:']
    lines.append('IF DEF(GLYPH_DRAW)')
    for i,bucket in enumerate(buckets):
        lines.append(f'    db (WaitBucket{i}-WaitMiss)/2' if bucket else '    db 0')
    lines.append('ELSE')
    for i,bucket in enumerate(buckets):
        lines.append(f'    dw WaitBucket{i}' if bucket else '    dw WaitMiss')
    lines += ['ENDC','WaitMiss:','    db 0']
    for i,bucket in enumerate(buckets):
        if bucket:
            lines.extend(['IF DEF(GLYPH_DRAW)','    db 0','    ASSERT (@-WaitMiss) < 512 && ((@-WaitMiss) & 1) == 0','ENDC'])
            lines.extend([f'WaitBucket{i}:',db(b''.join(bucket)+bytes(1))])
    return '\n'.join(lines)+'\n'


def draw_pairs(lines):
    if [y for _,y,_ in lines]!=[1,3]:raise ValueError('expected two native rows')
    slots={};result=bytearray()
    for g,y,ticks in lines:
        row=bytearray()
        for refs in ticks:
            for ref in refs:
                row.append(slots.setdefault(ref,128+len(slots)))
        if len(row)%2 or len(row)>2*len(ticks) or len(slots)>24:raise ValueError('unsupported draw geometry')
        if len(row)<2*len(ticks):
            blank=next(v for k,v in slots.items() if not any(g.patterns[k]))
            row.extend([blank]*(2*len(ticks)-len(row)))
        result.extend(row)
    return bytes(result)


def combined(work,events,forward=False,direct=False,empty=False,box=False,dual=False,keyed=False,probe=None,column_probe=False,release_probe=False):
    prepare(work,compact=True)
    counts=None
    if release_probe=='glyph':
        from .glyph_ticks import split
        events=list(split(events))
        counts={g.key:len(g.patterns) for _,lines in events for g,_,_ in lines}
    (work/'events.inc').write_text(encode(events,column_probe))
    if direct or empty:
        table = offsets(events)
        (work/'offsets.inc').write_text(db(table)+'\n')
        data,syms = link(work,'empty_gateway.asm' if empty else 'direct.asm')
        if data[syms['DirectOffsets']:syms['EventIndex']]!=table:
            raise ValueError('bad direct offsets')
    else:
        if keyed:
            import json
            rows=json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
            (work/'wait_keys.inc').write_text(wait_source(rows))
            if probe:
                from .ready_boundary import probe_table,column_table
                drawing=isinstance(release_probe,tuple)
                table=column_table(probe,rows,drawing or release_probe in ('cycle','pair','batch','glyph'),counts) if column_probe else probe_table(probe,rows,events)
                if drawing:
                    name=release_probe[1]
                    n,=[i for i,k in enumerate(rows,1) if k['group']==name]
                    lines,=[lines for _,lines in events if lines and all(g.key==name for g,_,_ in lines)]
                    pairs=draw_pairs(lines)
                    (work/'draw.inc').write_text(f'DEF DRAW_ID EQU {n}\nDEF DRAW_HEAD EQU {len(lines[0][2])}\nDEF DRAW_BODY EQU {len(lines[1][2])}\n')
                    table+='DrawPairs::\n'+db(pairs)+'\n'
                (work/'probe.inc').write_text(table)
        bridge='resident_probe.asm' if release_probe=='resident' else 'release_probe.asm'
        if release_probe=='cycle':bridge='cycle_probe.asm'
        if release_probe=='pair':bridge='pair_probe.asm'
        if release_probe=='batch':bridge='batch_probe.asm'
        if release_probe=='glyph':bridge='glyph_probe.asm'
        if isinstance(release_probe,tuple):bridge='draw_probe.asm'
        data,syms = link(work,bridge if release_probe else 'column_probe.asm' if column_probe else 'probe.asm' if probe else 'keyed.asm' if keyed else 'dual.asm' if dual else 'box.asm' if box else 'forward.asm' if forward else 'combined.asm')
        if (dual or keyed) and (data[0x18c1:0x18c4] != bytes.fromhex('cd8800') or
                     data[0x88:0x8e] != bytes.fromhex('cd6100c31a0d') or
                     data[0xbabe:0xbac4] != bytes.fromhex('cd8200cd1a0d')):
            raise ValueError('dual hook mismatch')
    verify(data[SIZE:syms['EventEnd']],syms['EventIndex']-SIZE,syms['PlanePool']-SIZE,events)
    return data,syms


def check(events,forward=False,direct=False,empty=False,box=False,dual=False,keyed=False,probe=None,column_probe=False,release_probe=False):
    with tempfile.TemporaryDirectory(dir=ROOT/'local') as d:
        old = assemble(Path(d),True)
    with tempfile.TemporaryDirectory(dir=ROOT/'local') as d:
        new = combined(Path(d),events,forward,direct,empty,box,dual,keyed,probe,column_probe,release_probe)
    count = compare(old,new)
    size = new[1]['RuntimeEnd']-SIZE
    print(count,'legacy transfers;',size,'bytes;',16384-size,'free')
    return new


if __name__=='__main__':
    check(list(compile_ticks(*map(Path,sys.argv[1:]))))
