"""Compare natural GB execution against original and the locked dialogue clauses."""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from .event_keys import ROOT, build_runner, capture, route_input, reads

L = '1c850e3ac25cebb1b8f9fd3401972fb3ecbd74d534aee6ede1796a90df331350'
LOCK = (ROOT/'data/ordinary-batch.json').read_bytes()
if sha256(LOCK).hexdigest() != 'dc75b7507d8065165accdbb870b12c697ba85b4494d6f3f7312d3a13ab94f3b0':
    raise ValueError('batch changed')
batch = json.loads(LOCK)
records = {r['offset']:r for r in batch['records']}


def collect(version):
    os.environ.update(ONI_EVENT_TIMING='1', ONI_SEMANTICS='1', ONI_PHASE_TICKS='1', ONI_INPUT_EDGES='1')
    runner,boots,rom = build_runner()
    if version == 'l':
        rom = (ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
        if sha256(rom).hexdigest()!=L: raise ValueError('candidate changed')
    elif version != 'original': raise ValueError(version)
    print(version, runner.parent.name, flush=True)
    for model,boot in boots.items():
        for label,route in batch['routes'].items():
            stream = route_input(route,model)
            capture(runner,model,boot,rom,label,[len(stream)//2],stream)
    (runner.parent/'image.sha256').write_text(sha256(rom).hexdigest())


def cursor(row):
    return row[10]*16384 + row[11]


def require(ok, where, problem):
    if not ok:
        raise ValueError(f'{where}: {problem}')


def expansion(rows, record, rom):
    """Check each main byte, nested glyphs and actual return to the caller."""
    pending = None
    at = record['offset']
    refs = []
    for row in rows:
        f,bank,pc,af,_,_,_,sp,ret = row[:9]
        if pc not in (0x1751,0x173b,0x16fc):
            continue
        label = f"{record['record']} frame {f} ${at:x}"
        require(bank==0x21, label, 'caller bank')
        if pc == 0x173b:
            require(pending is not None and count>0 and (sp,ret,cursor(row))==(0xdffb,0x16fc,at+1),
                    label, 'reference return')
            pending = None
        elif pc == 0x16fc:
            require(pending is None and (sp,ret,cursor(row))==(0xdffd,0x6e8b,at+1), label, 'main return')
        elif sp == 0xdffb:
            at += 1
            value = af>>8
            require(pending is None and at<record['next'] and (ret,cursor(row),value)==(0x16fc,at+1,rom[at]),
                    label, 'main byte or missing return')
            if value>=128:
                pending,count = value,0
                refs.append(value)
        else:
            require(pending is not None and af>>8<0x7b, label, 'unexpected nested glyph')
            if pending == 128:
                require((sp,ret,row[10],row[11])==(0xdff1,0x1747,12,(at+1)%16384),label,'hero path')
            else:
                require((sp,ret,row[10])==(0xdff3,0x172d,12) and rom[cursor(row)-1]==af>>8,
                        label, 'dictionary path')
            count += 1
    require(pending is None and at+1==record['next'], record['record'], 'incomplete expansion')
    return refs


def blocks(path, rom):
    commands, events = [], []
    active = None
    for r in reads(path):
        pc = r[2]
        if pc==0x2030:
            fetch = (r[1]&31)*16384 + r[6]-0x4000
        if pc==0x6960 and r[1]==0x21:
            commands.append((cursor(r)-1,r[3]>>8))
            require(fetch==cursor(r)-1 and rom[fetch]==r[3]>>8,r[0],'physical fetch')
        if pc==0x6e88 and r[1]==0x21:
            require(active is None,r[0],'interruption')
            active = records.get(cursor(r)-1)
            if active:
                require(commands[-1]==(active['offset'],0x57) and r[7]==0xdfff,r[0],'dispatch')
                index,rows = len(commands),[]
        if active:
            rows.append(r)
            if pc==0x6e8b and r[1]==0x21:
                require(r[7]==0xdfff and cursor(r)==active['next'],r[0],'event return')
                events.append((active,index,rows))
                active = None
    require(active is None,path.name,'truncation')
    return commands,events


def semantic(rows):
    for r in rows:
        pc = r[2]
        if pc in (0x1751,0x173b,0x16fc,0x6e8b,0x17ea,0x17ed,0x17c2,0x186a,0x18c4,
                  0x1bd5,0x1be5,0x17e8,0x1a7b):
            yield (pc,cursor(r),r[3]>>8 if pc==0x1751 else None,r[7],r[8] if pc!=0x18c4 else None)


def controls(rows):
    waits = []
    for r in rows:
        if r[2]==0x186a:
            waits.append([cursor(r),r[8],False])
        if r[2]==0x18c4:
            require(waits and waits[-1][0]==cursor(r) and not waits[-1][2],r[0],'confirmation')
            waits[-1][2] = True
    return waits


def anchors(path):
    return [(r[0],r[2],r[3]>>8,r[7],cursor(r)) for r in reads(path)
            if r[2] in (0x6e88,0x6e8b,0x1751,0x18c4)]


def compare(source, candidate, pixels):
    from .display_check import check,images,windows
    from .dialogue_tiles import prepare
    rom = (ROOT/'roms/original/oni5_original.gb').read_bytes()
    require(sha256(rom).hexdigest()==(source/'image.sha256').read_text()==
            '870f83f781c103925f206f35b71cdda6a0493e5b4c70d70b49cade145c35f127',source,'original')
    require((candidate/'image.sha256').read_text()==L,candidate,'candidate')
    plans,_,_ = prepare(ROOT/'local/batch-ga3t0zq3',ROOT/'local/m04/fusion12.zip')
    texts = {r.key:r for r in plans}
    cases = {c['id']:c for c in json.loads((ROOT/'data/ordinary-lines.json').read_bytes())}
    keys = json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    expected = images()
    result = []
    for model in ('dmg','sgb'):
        seen,groups = set(),set()
        for route in batch['routes']:
            label = f'{route}-{model}'
            cmd,a = blocks(source/label,rom)
            other,b = blocks(candidate/label,rom)
            require(cmd==other,label,'event dispatch sequence')
            require(anchors(candidate/label)==anchors(pixels/label),label,'pixel witness mismatch')
            actual = list(windows(pixels/label))
            offset = 0
            for n,((r,i,left),(match,j,right)) in enumerate(zip(a,b,strict=True),1):
                key = r['record']
                site = f'{label} #{n} {key}'
                require((r,i)==(match,j),site,'context')
                original,local = left[0][0],right[0][0]
                # Story and village records each have one canonical context;
                # only repeated map roots need route and frame disambiguation.
                context, = [c for c in r['contexts'] if len(r['contexts'])==1 or
                            (c['route']==route and c[model]==original)]
                if context['route']==route and context[model]==original:
                    seen.add(context['id'])
                refs = expansion(left,r,rom)
                require(refs==expansion(right,r,rom)==[128+v.get('macro',0) for _,vs,_ in cases[key]['segments'] for v in vs],site,'references')
                plan = texts[key]
                require([c.text for c in plan.clauses]==[s.replace('{hero}','琥金丸') for s,_,_ in cases[key]['segments']],site,'hero rendering')
                pages = [f'{key}:{k}' for k,_ in enumerate(plan.pages())]
                selected = actual[offset:offset+len(pages)]
                require([keys[v-1]['group'] for v,*_ in selected]==pages and
                        all(local<=w[1]<=w[3]<=right[-1][0] for w in selected),site,'display groups')
                groups.update(pages)
                offset += len(pages)
                require(list(semantic(left))==list(semantic(right)),site,'native control sequence')
                actions = [x[3]>>8 for x in right if x[2]==0x1751 and x[7]==0xdffb and 123<=x[3]>>8<=128]
                require(actions==r['controls'],site,'locked controls including hero')
                actions = [v for v in actions if v!=128]  # hero counted separately
                waits = controls(left)
                require(waits==controls(right),site,'auto/confirm')
                require(cmd[i]==(r['next'],cases[key]['next_opcode']),site,'successor')
                result.append([label,n,context['id'],original,local,left[-1][0],right[-1][0],len(pages),
                               refs.count(128),len(refs)-refs.count(128),len(waits),sum(not w[2] for w in waits),
                               f'{cmd[i][0]:05X}',f'{cmd[i][1]:02X}', ''.join({124:'C',125:'L',126:'W',127:'E'}[v] for v in actions)])
            require(offset==len(actual)==(25 if route=='auto' else 42),label,'group count')
            require(check(pixels/label,expected),label,'pixel mismatch')
            print(label,len(cmd),'commands',len(a),'events',offset,'groups')
        require(len(seen)==33 and len(groups)==42,model,'coverage')
    return result


if __name__=='__main__':
    if sys.argv[1]=='capture':
        collect(sys.argv[2])
    else:
        table = compare(*map(Path,sys.argv[1:4]))
        with Path(sys.argv[4]).open('x',newline='',encoding='utf8') as f:
            writer = csv.writer(f,lineterminator='\n')
            writer.writerow('route,ordinal,context,original_start,L_start,original_return,L_return,groups,hero,macro,waits,auto,next_hex,opcode_hex,controls'.split(','))
            writer.writerows(table)
        print('events',len(table),'groups,hero,macro,waits,auto',*[sum(c) for c in list(zip(*table))[7:12]])
