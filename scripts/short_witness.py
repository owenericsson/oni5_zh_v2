"""Paired continuous DMG/SGB video capture for the first conversation and repeat."""
import os
import json
import subprocess
import sys
from pathlib import Path
from .prototype_trace import ROOT, build_runner, inputs, check_log, reads, record
from .cold_boot import checked, load_inputs
import tempfile
from .prototype_resources import LINES, font

FRAMES = (*range(15440,15701),*range(15880,16141))


def expected(frame,model,glyphs,key='Short'):
    """Independent of tile IDs, unpack the selected BDF glyphs directly."""
    first = 15453 if frame<15880 else 15892
    paper = bytes((255,255,255,0) if model=='dmg' else (255,247,231,0))
    region = bytearray(paper*144*48)
    delays = (0,12,84)
    if key=='Hero':
        first,delays = 18448,(0,19)
    for y,(line,delay) in enumerate(zip(LINES[key],delays,strict=True)):
        for x,c in enumerate(line):
            start = first+delay+12*(x//2)
            if key=='Hero' and not y and x>=2:
                start -= 1
            if frame<start:
                break
            bits = int.from_bytes(glyphs[c],'big')
            for i in range(144):
                if bits & 1<<(143-i):
                    p = 4*((16*y+2+i//12)*144+12*x+i%12)
                    region[p:p+4] = bytes(4)
    return region


def capture(runner, model, boot, image, label, frames=FRAMES, stream=None):
    if stream is None:
        case = json.loads((ROOT/'tests/route.json').read_bytes())
        stream = inputs(case['new'],case['wait_before'].get(model,{}))[0]
    stream = bytearray(stream[:2*frames[-1]])
    stream[1::2] = bytes(frames[-1])
    for n in frames:
        stream[n*2-1] = 1
    folder = runner.parent/(label+'-'+model)
    folder.mkdir()
    env = dict(os.environ)
    env.pop('ONI_EXPAND',None)
    if len(image)==524288:
        env['ONI_EXPAND']='1'
    result = subprocess.run([runner,model,str(frames[-1]),'route'],input=boot+image+bytes(4)+stream,
                            env=env,cwd=folder,capture_output=True,check=True,timeout=150)
    check_log(model,result.stderr)
    (folder/'frames.bin').write_bytes(result.stdout)
    return folder


def transition(original, prior, following, chinese):
    # During the wipe each eight-pixel fetch is either still text or already
    # map. Where both original layers have the same pixels, use the adjacent
    # right fetch (left-to-right erase), never inspect candidate pixels.
    out = bytearray(original)
    for y in range(48):
        text = True
        for col in reversed(range(18)):
            start = (y*144+col*8)*4
            span = slice(start,start+32)
            if original[span]!=prior[span]:
                text = False
            elif prior[span]!=following[span]:
                text = True
            if text:
                out[span] = chinese[span]
    return out


def summary(path,model):
    w,h,off = (160,144,0) if model=='dmg' else (256,224,40*256+48)
    size = 16811+4*w*h
    folders = [path/(k+'-'+model) for k in ('source','short')]
    events = [[(t[0],t[2],t[9:13]) for t in reads(d) if t[2] in (0x16f0,0x186a,0x6e8b) and t[0]>15400] for d in folders]
    if len(events[0])!=6 or events[0]!=events[1]:
        raise ValueError(f'{model} event drift {events}')
    a,b = [(d/'frames.bin').read_bytes() for d in folders]
    if len(a)!=len(b) or len(a)!=size*len(FRAMES)+8196:
        raise ValueError('bad sample count')
    glyphs = font()
    def rect(frame):
        return b''.join(frame[(off+i*w+8)*4:(off+i*w+152)*4] for i in range(8,56))
    for j,n in enumerate(FRAMES):
        start = j*size+16811
        x = bytearray(a[start:start+4*w*h])
        y = b[start:start+4*w*h]
        if 15452<=n<=15673 or 15891<=n<=16113:
            region = expected(n,model,glyphs)
            if n in (15673,16113):
                region = transition(rect(x),rect(memoryview(a)[start-size:]),
                                    rect(memoryview(a)[start+size:]),region)
            for row in range(48):
                i = (off+(row+8)*w+8)*4
                x[i:i+576] = region[row*576:row*576+576]
        if x!=y:
            pixel = next(i//4 for i,(u,v) in enumerate(zip(x,y)) if u!=v)
            raise ValueError(f'{model} frame {n} pixel {pixel%w},{pixel//w}')
        if a[j*size+8192:j*size+8352]!=b[j*size+8192:j*size+8352]:
            raise ValueError(f'{model} frame {n} OAM')
        if n<=15444 or 15679<=n<=15883 or n>=16119:
            if a[j*size:j*size+8192]!=b[j*size:j*size+8192]:
                raise ValueError(f'{model} frame {n} unrestored VRAM')
    print(model,len(FRAMES),'frames, OAM, VRAM restore and event timing PASS')


HERO_FRAMES = range(18440,18761)


def check_hero(source, candidate, model):
    w,h,off = (160,144,0) if model=='dmg' else (256,224,40*256+48)
    size = 16811+4*w*h
    a,b = [(d/'frames.bin').read_bytes() for d in (source,candidate)]
    if len(a)!=len(b) or len(a)!=len(HERO_FRAMES)*size+8196:
        raise ValueError('Hero sample count')
    events = [[(t[0],t[2],t[5],t[6],t[10],t[11]) for t in reads(d)
               if t[0] in HERO_FRAMES and t[2] in (0x176e,0x186a,0x6e8b)]
              for d in (source,candidate)]
    name = [e[3] for e in events[0] if e[1]==0x176e and e[4:]==(12,0xd0c)]
    if name!=list(range(0xd002,0xd007)) or events[0]!=events[1]:
        raise ValueError(f'{model} Hero cursor or timing drift: {name}')
    glyphs = font()
    for j,n in enumerate(HERO_FRAMES):
        base = j*size
        start = base+16811
        x = bytearray(a[start:base+size])
        if 18448<=n<=18745:
            region = expected(n,model,glyphs,'Hero')
            for row in range(48):
                i = (off+(row+8)*w+8)*4
                x[i:i+576] = region[row*576:row*576+576]
        if x!=b[start:base+size]:
            pixel = next(i//4 for i,v in enumerate(x) if v!=b[start+i])
            raise ValueError(f'{model} Hero frame {n} pixel {pixel%w},{pixel//w}')
        for pos,count in ((8192,160),(8619+0x1001,6),(0,8192 if n<18445 or n>=18749 else 0)):
            i = base+pos
            if a[i:i+count]!=b[i:i+count]:
                raise ValueError(f'{model} Hero frame {n} mismatch at {pos}')
    print(model,'Hero',len(HERO_FRAMES),'frames, name reads, timing, restore PASS')


def title(runner, model, boot, image):
    cfg = load_inputs()[0]
    frame = str(cfg['frame'])
    for run in range(2):
        with tempfile.TemporaryDirectory(dir=runner.parent) as d:
            result = subprocess.run([runner,model,frame,frame],input=boot+image,cwd=d,
                                    env=dict(os.environ,ONI_EXPAND='1'),capture_output=True,
                                    check=True,timeout=30)
        checked(model,result.stdout,cfg['models'][model]['rgbx_sha256'])
        check_log(model,result.stderr)
    print(model,'title',frame,'2/2 PASS')


def full(reference, candidate, model, choice=False):
    size = 16811+4*(160*144 if model=='dmg' else 256*224)
    a,b = [(d/'samples.bin').read_bytes() for d in (reference,candidate)]
    if len(a)!=39*size+8196 or len(a)!=len(b) or a[-8196:]!=b[-8196:]:
        raise ValueError(model+' sample count or save')
    if choice:
        from .choice_witness import options, choice_patterns, apply_patterns
        w,off = (160,0) if model=='dmg' else (256,40*256+48)
        pages = list(options(model))
        patterns = choice_patterns()
        a = bytearray(a)
        for i in (33,34):  # price and paid; the latter is faded out
            z = i*size
            area = pages[a[z+8423]>>6]
            apply_patterns(memoryview(a)[z:z+8192],patterns,True)
            for row in range(32):
                pos = z+16811+4*(off+w*(40+row)+8)
                a[pos:pos+96] = area[row*96:row*96+96]
    for i in range(39):
        if i in (7,9):
            continue   # talk and again: checked by full-frame replay
        for start,end in ((0,8352),(16811,size)):
            if a[i*size+start:i*size+end]!=b[i*size+start:i*size+end]:
                raise ValueError(f'{model} non-target anchor {i}')
    events = [[(t[0],t[2],t[7],t[9:13]) for t in reads(d) if t[2] in (0x6e88,0x6e8b)] for d in (reference,candidate)]
    if len(events[0])!=80 or events[0]!=events[1]:
        raise ValueError(model+' event contract')
    print(model,'37 anchors, 40 event pairs, save PASS')


if __name__=='__main__':
    runner,boots,original = build_runner()
    image = Path(sys.argv[1]).read_bytes()
    for m,boot in boots.items():
        title(runner,m,boot,image)
        capture(runner,m,boot,original,'source')
        capture(runner,m,boot,image,'short')
        summary(runner.parent,m)
        if '--hero' in sys.argv[2:]:
            capture(runner,m,boot,original,'before',HERO_FRAMES)
            capture(runner,m,boot,image,'hero',HERO_FRAMES)
            check_hero(runner.parent/('before-'+m),runner.parent/('hero-'+m),m)
        full(record(runner,m,boot,original,'base'),record(runner,m,boot,image,'full'),m,'--choice' in sys.argv[2:])
