"""Supplement only: handle the witnessed DMG encounter without changing game state."""
import os
import struct
import subprocess
from .short_witness import ROOT, build_runner, capture, reads, check_log
from .choice_route import RULES, read_json, inputs, observe, route
from .choice_witness import frames
from .cold_boot import png
from .route import check, digest

PACKET = struct.Struct('<8192s160s128s127s12s8192s92160s')


def unpack(folder, data, ns, marks):
    if len(data)!=len(ns)*PACKET.size+8196 or data[-8196:-8192]!=struct.pack('<I',8192):
        raise ValueError('invalid samples')
    rows = {}
    for key,n in marks.items():
        sample = PACKET.unpack_from(data,ns.index(n)*PACKET.size)
        rows[key] = observe(sample,RULES['fields'])
        (folder/f'{key}.png').write_bytes(png(sample[-1],160,144))
    return rows


def run():
    runner, boots, _ = build_runner()
    image = (ROOT/'roms/build/draw-glyph-l/prototype.gb').read_bytes()
    if digest(image)!='1c850e3ac25cebb1b8f9fd3401972fb3ecbd74d534aee6ede1796a90df331350':
        raise ValueError('expected L')
    case = read_json('tests/route.json')
    waits = case['wait_before'].get('dmg',{})
    extra = inputs({'fight':'A*27 _300'}, {})[0]
    shift = len(extra)//2
    for mode in ('save','yes','no'):
        stream, marks = inputs(case['new'],waits) if mode=='save' else route('dmg',mode)
        stream[29000*2:29000*2] = extra
        points = {'field':28520,'back':30090,**{k:n+shift for k,n in marks.items() if n>29000}}
        ns = sorted(set(points.values()) | ({n+shift for n in frames('dmg',mode)} if mode!='save' else set()))
        folder = capture(runner,'dmg',boots['dmg'],image,mode,ns,stream)
        data = (folder/'frames.bin').read_bytes()
        rows = unpack(folder,data,ns,points)
        check('field',rows['field'],{'money':21})
        check('back',rows['back'],{'money':43,'context':rows['field']['context']})
        check('price',rows['price'],{'money':43,'context':'0c9f27c327'})
        for key in points:
            if points[key]>=points['price']:
                paid = mode!='no' and key not in ('price','selection')
                check(key,rows[key],{'money':23 if paid else 43,'items':rows['field']['items']})
        if mode!='save':
            events = [(t[0]-shift,hex(t[2])) for t in reads(folder) if 30940<=t[0]-shift<=marks['inn_exit'] and
                      (t[2] in (0x14e8,0x1bbd) or (t[2]==0x1934 and t[6]==0x7161))]
            print(mode,'balance',rows['leave']['money'],'events',events)
            if len(events)!=(4 if mode=='yes' else 6) or data[-8192:]!=b'\xff'*8192:
                raise ValueError(mode)
            continue
        check('done',rows['done'],{k:rows['rest'][k] for k in ('maps','state')})
        path = runner.parent/'restart-dmg'
        path.mkdir()
        keys, anchors = inputs(case['restart'],waits)
        result = subprocess.run([runner,'dmg',str(len(keys)//2),'route'],cwd=path,
            input=boots['dmg']+image+data[-8196:]+keys,env=dict(os.environ,ONI_EXPAND='1'),
            check=True,capture_output=True,timeout=90)
        check_log('dmg',result.stderr)
        (path/'frames.bin').write_bytes(result.stdout)
        loaded = unpack(path,result.stdout,list(anchors.values()),anchors)['loaded']
        check('loaded',loaded,{k:rows['done'][k] for k in ('state','money','items','bg','hero','pixels')})
        print('DMG fresh boot, balance, inventory, state and picture match')


if __name__=='__main__':
    run()
