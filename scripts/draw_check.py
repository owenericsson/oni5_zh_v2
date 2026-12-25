"""Cold boot the two-row fixture and vary only the confirmation pulse."""
from .original_check import ROOT, os, json, Path, build_runner, sha256, capture, route_input
from .phase_check import clock
from .transfer_check import shift_pulse
import sys


def run(*existing):
    image = (ROOT/'roms/build/draw-first-a/prototype.gb').read_bytes()
    if sha256(image).hexdigest() != '3bd637be7c7d0fc22012853be1c2370434a053815ac81e32ebbf4d32bf7701b1':
        raise ValueError('fixture image')
    if existing:
        normal, delayed = map(Path, existing)
    else:
        os.environ.update(ONI_PHASE_TICKS='1', ONI_INPUT_EDGES='1')
        runner, boots, _ = build_runner()
        normal = delayed = runner.parent
    route = json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['routes']['east']
    for model, pixels in [('dmg', 92160), ('sgb', 229376)]:
        if not existing:
            stream = route_input(route, model)
            capture(runner, model, boots[model], image, 'draw', list(range(9080,9341)), stream)
            capture(runner, model, boots[model], image, 'delay', [9340], shift_pulse(stream,9181,12))
        folder = normal/('draw-'+model)
        size = 16811+pixels
        vram = (folder/'frames.bin').read_bytes()[90*size:90*size+8192]
        for addr, row in [(0x1822,'808284'), (0x1842,'818385'), (0x1862,'86888a8c8e90919090'), (0x1882,'87898b8d8f90929090')]:
            if vram[addr:addr+len(row)//2] != bytes.fromhex(row):
                raise ValueError((model, 'map', addr))
        for path, frame in [(folder,9188), (delayed/('delay-'+model),9200)]:
            hits = [(x[2],x[0]) for x in clock(path)[0] if x[11]==0x3417 and x[2] in (0x18cb,0x6e8b)]
            if len(hits)!=2 or hits[0]!=(0x18cb,frame) or hits[1][0]!=0x6e8b or not frame<hits[1][1]<9260:
                raise ValueError((model, frame, hits))
            print(model, 'confirm/return', frame, hits[1][1])


if __name__=='__main__':
    run(*sys.argv[1:])
