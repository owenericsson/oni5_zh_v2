"""Compile private, paired-column tile transfers and original base-font restores."""
from hashlib import sha256
import json
from .tile_plan import ROOT, Stage, candidate_slots, compose, plan, compile_runs

CONFIG = json.loads((ROOT/'data/prototype-lines.json').read_bytes())
LINES = {k:tuple(row.format_map(CONFIG['names']) for row in rows)
         for k,rows in CONFIG['lines'].items()}


def font():
    cfg = json.loads((ROOT/'data/dialogue-study.json').read_bytes())
    runs = [dict(id=k,text=''.join(rows)) for k,rows in LINES.items()]
    index, data = compile_runs(runs,cfg,(ROOT/'local/m04/fusion12.zip').read_bytes())
    if data is None:
        raise ValueError(index['missing'])
    return {c:data[i*18:i*18+18] for i,c in enumerate(index['glyphs'])}


def original_font():
    expected = json.loads((ROOT/'data/event-codec.json').read_bytes())['font_sha256']
    for path in sorted((ROOT/'local/m03').glob('village-*/dmg/font-name.bin')):
        data = path.read_bytes()[:1280]
        if sha256(data).hexdigest()==expected:
            return data
    raise ValueError('need verified M03 font snapshot')


def batch(pairs):
    result = bytearray()
    for address, tile in pairs:
        result.extend(address.to_bytes(2,'big')+bytes([len(tile)])+tile)
    return bytes(result)+b'\0'


def db(data):
    return 'db '+','.join(str(b) for b in data)


def planes(data):
    if len(data)%16 or data[::2]!=data[1::2]:
        raise ValueError('not paired monochrome planes')
    return data[::2]


def prepare(work, compact=False):
    glyphs, original = font(), original_font()
    out = []
    def restore(step):
        if compact:
            return bytes((a>>4)&255 for a in step.restore)+b'\0'
        return batch((a,original[a-0x8800:a-0x87f0]) for a in step.restore)

    def transfer(loads):
        if compact:
            return batch((a,planes(t)) for a,t in loads)
        return batch(loads)
    for key,rows in LINES.items():
        tiles = [compose(glyphs[c] for c in s) for s in rows]
        stage = Stage(key,sum(tiles,()),1,2,0)
        slots = candidate_slots()
        if key=='Hero':
            slots = tuple(a for a in slots if (a>>4)&255 in CONFIG['hero_preload_slots'])
        if key=='Choice':
            slots = tuple(a for a in slots if (a>>4)&255 in CONFIG['choice_slots'])
        step, = plan([stage],slots)
        if key=='Choice':
            if [len(t) for t in tiles]!=[4,4] or len(step.loads)!=8:
                raise ValueError('expected two single-cell options')
            out += ['ChoiceTiles:',db(transfer(step.loads)), 'ChoiceMaps:']
            for i in range(0,8,2):
                out.append(db(bytes(a>>4&255 for a in step.refs[i:i+2])+b'\xcd'))
            out += ['ChoiceOriginal:',db(restore(step))]
            continue
        pending = dict(step.loads)
        payload = []
        pos = 0
        out.append(key+'Maps:')
        if key=='Scroll':
            if len(tiles)!=5:
                raise ValueError('expected five scrolling lines')
            for y,line in enumerate(tiles):
                width = len(line)//2
                refs = step.refs[pos:pos+len(line)]
                loads = [(a,pending.pop(a)) for a in refs if a in pending]
                if width>18 or len(loads)>12:
                    raise ValueError('scroll row exceeds transfer budget')
                label = f'ScrollRow{y}'
                out.append('dw '+label)
                payload += [label+':', db(transfer(loads)), label+'Map:']
                for j in (0,width):
                    payload.append(db(bytes(a>>4&255 for a in refs[j:j+width]).ljust(18,b'\xcd')))
                pos += len(line)
            tiles = []
        for y,line in enumerate(tiles):
            width = len(line)//2
            if width>12:
                raise ValueError('unsupported column count')
            for x in range(0,width,3):
                label = f'{key}Load{y}_{x}'
                refs = [step.refs[pos+i+j] for i in range(x,min(x+3,width)) for j in (0,width)]
                loads = [(a,pending.pop(a)) for a in refs if a in pending]
                if compact and key=='Hero':
                    label = '0'  # HeroAll is preloaded; .hero skips the pointer.
                else:
                    payload += [label+':',db(batch(loads))]
                out += ['dw '+label,db(bytes((a>>4)&255 for a in refs).ljust(6,b'\0'))]
            out.append(f'ds {48-8*((width+2)//3)},0')
            pos += len(line)
        if pending:
            raise ValueError('unloaded tile')
        out.extend(payload)
        if key=='Hero':
            if len(step.loads)>24 or [len(t) for t in tiles]!=[10,12]:
                raise ValueError('Hero: transfer or reveal timing exceeded')
            out += ['HeroAll:',db(transfer(step.loads))]
        chunk = (len(step.restore)+2)//3
        if not 1<=chunk<=16 or chunk*2>=len(step.restore):
            raise ValueError(f'{key}: unsafe three-frame restore')
        out.append(f'DEF {key}Chunk EQU {chunk}')
        out.append(key+'Original:')
        out.append(db(restore(step)))
    if compact:
        out += ['BasePlanes:',db(planes(original[:16*len(candidate_slots())]))]
    (work/'resources.inc').write_text('\n'.join(out)+'\n')
