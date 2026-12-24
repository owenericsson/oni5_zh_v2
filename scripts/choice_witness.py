"""Natural inn branch captures, including the subsequent event and menu."""
from .choice_route import route, RULES, observe
import struct
from .short_witness import capture, build_runner, font, LINES, reads
from pathlib import Path
import argparse


def frames(model, branch):
    _, marks = route(model,branch)
    return [*range(30940,marks['inn_exit']+15),marks['rest'],marks['menu'],marks['leave']]


def collect(runner,model,boot,image,key,branch):
    return capture(runner,model,boot,image,key+'-'+branch,frames(model,branch),route(model,branch)[0])


def options(model):
    colors = ('ffffff','aaaaaa','555555','000000') if model=='dmg' else ('fff7e7','bdbdbd','525252','000000','211810')
    paper = bytes.fromhex(colors[0]+'00')
    glyphs = font()
    for color in colors:
        ink = bytes.fromhex(color+'00')
        area = bytearray(paper*24*32)
        for line,(c,) in enumerate(LINES['Choice']):
            bits = int.from_bytes(glyphs[c],'big')
            for i in range(144):
                if bits & (1<<(143-i)):
                    k = ((16*line+2+i//12)*24+i%12)*4
                    area[k:k+4] = ink
        yield area


def choice_patterns():
    from .prototype_resources import CONFIG, compose
    glyphs = font()
    tiles = [t for c, in LINES['Choice'] for t in compose([glyphs[c]])]
    return tuple(zip(sorted(CONFIG['choice_slots']), tiles, strict=True))


def apply_patterns(vram,patterns,mapped):
    for j,(slot,tile) in enumerate(patterns):
        vram[16*slot:16*slot+16] = tile
        if mapped:
            pos = 0x1822+32*(j//2)
            vram[pos+j%2] = slot
            vram[pos+2] = 0xcd


def palette_index(model,branch,n,bgp):
    # SGB changes the region palette on the original farewell transition,
    # independently of the monochrome BGP register.
    if model=='sgb' and n>={'yes':31670,'no':31371}[branch] and bgp>>6==3:
        return 4
    return bgp>>6


def diagnose(source,target,model,branch):
    w,h,o = (160,144,0) if model=='dmg' else (256,224,40*256+48)
    size = 16811+4*w*h
    ns = frames(model,branch)
    a,b = [memoryview((d/'frames.bin').read_bytes()) for d in (source,target)]
    if len(a)!=len(b) or len(a)!=size*len(ns)+8196:
        raise ValueError('sample count')
    _,marks = route(model,branch)
    start = 30965 if model=='dmg' else 30968
    end = marks['inn_exit']-1
    pages = list(options(model))
    patterns = choice_patterns()
    errors = {}
    packet = struct.Struct(f'<8192s160s128s127s12s8192s{w*h*4}s')
    if a[-8196:]!=b[-8196:]:
        errors['battery']=ns[-1]
    anchors = {n:key for key,n in marks.items() if n>=marks['price']}
    def mismatch(key,n):
        span = errors.setdefault(key,[n,n,0])
        span[1] = n
        span[2] += 1
    for j,n in enumerate(ns):
        z = j*size
        if n in anchors:
            rows = [observe(packet.unpack_from(data,z),RULES['fields']) for data in (a,b)]
            for field in ('money','items','context','state'):
                if rows[0][field]!=rows[1][field]:
                    mismatch(field,n)
            paid = branch=='yes' and anchors[n] not in ('price','selection')
            if (rows[0]['money']!=RULES['expected']['paid' if paid else 'price']['money'] or
                    rows[0]['items']!=RULES['expected']['buy']['items']):
                raise ValueError(f'{model}/{branch} invalid baseline {n}')
        x = bytearray(a[z+16811:z+size])
        if start<=n<end:
            area = pages[palette_index(model,branch,n,a[z+8423])]
            for row in range(32):
                k=(o+(row+40)*w+8)*4
                x[k:k+96]=area[row*96:row*96+96]
        if x!=b[z+16811:z+size]:
            key = 'menu' if n>=marks['rest'] else 'exit' if n>=end else 'pixels'
            if key not in errors:
                p = next(i for i,v in enumerate(x) if b[z+16811+i]!=v)//4-o
                errors[key+'_xy']=[p%w,p//w]
            mismatch(key,n)
        if a[z+8192:z+8352]!=b[z+8192:z+8352]:
            mismatch('OAM',n)
        expected = bytearray(a[z:z+8192])
        if start-4<=n<marks['inn_exit']:
            apply_patterns(expected,patterns,start-1<=n<end)
        if expected!=b[z:z+8192]:
            mismatch('VRAM' if n>=marks['inn_exit'] else 'preload',n)
    events = [[(t[0],t[2],t[5:8],t[10:12]) for t in reads(d) if ns[0]<=t[0]<=marks['inn_exit'] and
               (t[2]==0x14e8 or t[2]==0x1bbd or (t[2]==0x1934 and t[6]==0x7161))] for d in (source,target)]
    if events[0]!=events[1] or len(events[0])!=(4 if branch=='yes' else 6):
        errors['events']=[[x[0],y[0]] for x,y in zip(*events) if x!=y] or list(map(len,events))
    return errors


def check(source,target,model,branch):
    errors = diagnose(source,target,model,branch)
    if errors:
        raise ValueError(f'{model}/{branch} {errors}')
    print(model,branch,len(frames(model,branch)),'pixels, OAM, exit, cursors, battery PASS')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('image',type=Path,nargs='?')
    parser.add_argument('--samples',type=Path,nargs=2,metavar=('BASE','PICK'))
    parser.add_argument('--branch',choices=('yes','no'))
    parser.add_argument('--model',choices=('dmg','sgb'))
    args=parser.parse_args()
    if args.samples:
        if args.image or not args.model or not args.branch:
            parser.error('--samples requires --model and --branch instead of image')
        check(*args.samples,args.model,args.branch)
        raise SystemExit(0)
    if not args.image:
        parser.error('provide image or --samples')
    runner,boots,original=build_runner()
    for m,boot in boots.items():
        if not args.model or m==args.model:
            for br in ('yes','no'):
                if args.branch and args.branch!=br:
                    continue
                check(collect(runner,m,boot,original,'base',br),
                      collect(runner,m,boot,args.image.read_bytes(),'pick',br),m,br)
