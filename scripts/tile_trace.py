"""Natural route, PPU fetches and committed VRAM writes. No ROM output."""
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from .route import ROOT, inputs, observe, check, check_log, compile_runner, load_inputs, digest

FRAME = struct.Struct('<384s384s384s2048s8s5s64s64sB2048s')


def capture():
    cfg, cache, archive, boots, rom = load_inputs()
    case = json.loads((ROOT/'tests/route.json').read_bytes())
    maps = json.loads((ROOT/'tests/route-maps.json').read_bytes())
    rules = json.loads((ROOT/'data/route.json').read_bytes())
    codec = json.loads((ROOT/'data/event-codec.json').read_bytes())
    (ROOT/'local/m04').mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='tiles-', dir=ROOT/'local/m04'))
    print(folder.relative_to(ROOT), flush=True)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        runner = compile_runner(Path(tmp), archive, cfg['sameboy'], tiles=True)
        for model, boot in boots.items():
            dest = folder/model
            dest.mkdir()
            stream, frames = inputs(case['new'], case['wait_before'].get(model, {}))
            n = len(stream)//2
            result = subprocess.run([runner, model, str(n), 'route'], cwd=dest, capture_output=True,
                                    input=boot+rom+bytes(4)+stream, timeout=150, check=True)
            check_log(model, result.stderr)
            spec = cfg['models'][model]
            packet = struct.Struct(f"<8192s160s128s127s12s8192s{spec['width']*spec['height']*4}s")
            if (dest/'tiles.bin').stat().st_size != n*FRAME.size:
                raise ValueError('incomplete tile recording')
            for i, (name, number) in enumerate(frames.items()):
                sample = packet.unpack_from(result.stdout, i*packet.size)
                if name in ('talk', 'join', 'stock', 'choose', 'price'):
                    if digest(sample[0][0x800:0xd00]) != codec['font_sha256']:
                        raise ValueError(f'{model}/{name}: font pool mismatch')
                target = maps[name]
                check(name, dict(frame=number, **observe(sample, rules['fields'])),
                      dict(rules['expected'].get(name, {}), maps=target[model] if isinstance(target,dict) else target))
            (dest/'anchors.json').write_text(json.dumps(frames))
            print(model, n, len(frames), flush=True)


if __name__ == '__main__':
    capture()
