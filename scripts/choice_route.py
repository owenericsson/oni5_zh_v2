"""Inn choice -> successor -> restored field -> working menu. No save input."""
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from .cold_boot import ROOT, check_log, compile_runner, load_inputs
from .route import digest, inputs, observe


def read_json(path):
    return json.loads((ROOT / path).read_bytes())


CASE = read_json('tests/choice-route.json')
RULES = read_json('data/route.json')


def route(model, branch):
    if model not in ('dmg', 'sgb') or branch not in ('yes', 'no'):
        raise ValueError('expected dmg/sgb and yes/no')
    case = read_json('tests/route.json')
    steps = {}
    for name, actions in case['new'].items():
        steps[name] = actions
        if name == 'price':
            break
    steps['selection'] = CASE['selection'][branch]
    steps.update(CASE['tail'])
    stream, frames = inputs(steps, case['wait_before'].get(model, {}))
    for key, n in CASE['timing'][model][branch].items():
        if not frames['selection'] < n < frames['rest'] or n in frames.values():
            raise ValueError(f'{key}: overlapping or invalid frame')
        frames[key] = n
        stream[n*2-1] = 1
    frames = dict(sorted(frames.items(), key=lambda item: item[1]))
    if sum(stream[1::2]) != len(frames):
        raise ValueError('sample count mismatch')
    return stream, frames


def replay(runner, folder, cfg, boot, rom, model, branch):
    stream, frames = route(model, branch)
    env = os.environ.copy()
    env.pop('ONI_EXPAND', None)
    if len(rom) == 524288:
        env['ONI_EXPAND'] = '1'
    elif len(rom) != 262144:
        raise ValueError('expected 256 or 512 KiB')
    folder.mkdir()
    result = subprocess.run([runner, model, str(len(stream)//2), 'route'],
                            input=boot + rom + bytes(4) + stream, env=env, cwd=folder,
                            capture_output=True, timeout=120, check=True)
    check_log(model, result.stderr)
    packet = struct.Struct(f"<8192s160s128s127s12s8192s{cfg['width']*cfg['height']*4}s")
    end = len(frames)*packet.size
    if len(result.stdout) != end+8196 or struct.unpack_from('<I', result.stdout, end)[0] != 8192:
        raise ValueError('bad route output')
    rows = {}
    for j, (key, n) in enumerate(frames.items()):
        if n < frames['price']:
            continue
        sample = packet.unpack_from(result.stdout, j*packet.size)
        row = observe(sample, RULES['fields'])
        rows[key] = dict(frame=n, state=digest(bytes.fromhex(row['state'])),
                         oam=digest(sample[1]), vram=digest(sample[0]),
                         **{k:row[k] for k in ('context','money','items','maps','pixels')})
    (folder/'summary.json').write_text(json.dumps(rows, indent=2)+'\n')
    return rows


def validate(model, branch, rows, reference=None):
    """Only the choice window may change; match the full exit and menu samples."""
    expected = RULES['expected']
    for key, row in rows.items():
        exited = key in ('inn_exit', 'rest', 'menu', 'leave')
        paid = branch == 'yes' and key not in ('price', 'selection')
        want = dict(items=expected['buy']['items'], money=expected['paid' if paid else 'price']['money'],
                    context=expected['rest' if exited or key == 'next' else 'price']['context'])
        if reference is not None:
            for field in ('frame', 'state', 'oam', 'vram', 'maps', 'pixels'):
                if exited or field in ('frame', 'state', 'oam'):
                    want[field] = reference[key][field]
        for field, value in want.items():
            if row[field] != value:
                raise ValueError(f"{model}/{branch}/{key}@{row['frame']}: {field} mismatch")
    if reference is None:
        if digest(json.dumps(rows, sort_keys=True).encode()) != CASE['reference_sha256'][model][branch]:
            raise ValueError(f'{model}/{branch}: original ten-anchor signature mismatch')
    elif set(rows) != set(reference):
        raise ValueError(f'{model}/{branch}: incomplete anchors')


def verify(candidate=None, runner=None):
    cfg, _, archive, boots, original = load_inputs()
    if digest(original) != RULES['rom_sha256']:
        raise ValueError('wrong reference')
    root = ROOT/'local/m04'
    root.mkdir(exist_ok=True, parents=True)
    folder = Path(tempfile.mkdtemp(dir=root, prefix='choice-'))
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        base = compile_runner(Path(tmp), archive, cfg['sameboy'])
        if runner is None and candidate is not None and len(candidate) == 524288:
            build = Path(tmp)/'prototype'
            build.mkdir()
            runner = compile_runner(build, archive, cfg['sameboy'], prototype=True)
        for model in ('dmg', 'sgb'):
            for branch in ('yes', 'no'):
                args = cfg['models'][model], boots[model]
                stem = f'{model}-{branch}'
                ref = replay(base, folder/stem, *args, original, model, branch)
                validate(model, branch, ref)
                if candidate is not None:
                    rows = replay(runner or base, folder/(stem+'-candidate'), *args, candidate, model, branch)
                    validate(model, branch, rows, ref)
    return folder


if __name__ == '__main__':
    print('PASS: original 4 routes x 10 anchors:', verify().relative_to(ROOT))
