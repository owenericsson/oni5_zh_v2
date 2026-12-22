"""Frame-synchronous title replay; saved runs contain no emulator save states."""

import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import threading

from .cold_boot import ROOT, check_log, compile_runner, load_inputs, png

BUTTONS = 'RIGHT LEFT UP DOWN A B SELECT START'.split()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def masks(case):
    limit = case['limit']
    if type(limit) is not int or not 1 <= limit <= 36000:
        raise ValueError('frame limit must be 1..36000')
    keys = bytearray(limit)
    for start, end, button in case['keys']:
        if not (type(start) is type(end) is int and 1 <= start <= end <= limit):
            raise ValueError('invalid input interval')
        bit = 1 << BUTTONS.index(button)
        for i in range(start - 1, end):
            keys[i] |= bit
    if any(k & 3 == 3 or k & 12 == 12 for k in keys):
        raise ValueError('opposite directions')
    return bytes(keys)


def plan_for(case, model, cfg, timeout):
    registry = json.loads((ROOT / 'data/title-events.json').read_text())
    if registry['rom_sha256'] != cfg['rom_sha256']:
        raise ValueError('event registry ROM mismatch')
    keys = masks(case)
    events = case['events']
    expected = case['expected'][model]
    if (not isinstance(events, list) or not events or len(events) != len(expected)
            or any(type(f) is not int or not 1 <= f <= len(keys) for f in expected)
            or expected != sorted(set(expected))):
        raise ValueError('invalid event sequence or expected frames')
    if timeout:
        limit = case['timeout_test']
        if len(expected) < 2 or type(limit) is not int or not expected[-2] <= limit < expected[-1]:
            raise ValueError('timeout must precede final event')
        keys = keys[:limit]
    return {'model': model, 'environment': cfg, 'masks': keys.hex(),
            'targets': [[name, registry[model][name]] for name in events]}


def observe(proc, plan, spec, folder):
    width, height = spec['width'], spec['height']
    size = 12 + 8192 + width * height * 4
    hits = []
    targets = plan['targets']
    keys = bytes.fromhex(plan['masks'])
    for frame, mask in enumerate(keys, 1):
        proc.stdin.write(bytes([mask]))
        proc.stdin.flush()
        packet = proc.stdout.read(size)
        if len(packet) != size:
            raise ValueError(f'frame {frame}: truncated core output ({len(packet)}/{size})')
        pixels = packet[8204:]
        screen = digest(pixels)
        if frame == plan['environment']['frame'] and screen != spec['rgbx_sha256']:
            raise ValueError(f'frame {frame}: title mismatch {screen}')
        name, target = targets[len(hits)]
        if screen != target and frame != len(keys):
            continue
        regs = dict(zip(('af', 'bc', 'de', 'hl', 'sp', 'pc'), struct.unpack('<6H', packet[:12])))
        state = {'frame': frame, 'mask': mask, 'registers': regs,
                 'wram': digest(packet[12:8204]), 'rgbx': screen}
        if screen == target:
            hits.append({'event': name, **state})
        if len(hits) == len(targets) or frame == len(keys):
            break
    (folder / 'stop.png').write_bytes(png(pixels, width, height))
    pending = targets[len(hits)][0] if len(hits) < len(targets) else None
    return {'status': 'timeout' if pending else 'hit', 'pending': pending, 'events': hits, 'stop': state}


def run(runner, folder, plan, boots, rom):
    model = plan['model']
    spec = plan['environment']['models'][model]
    keys = bytes.fromhex(plan['masks'])
    if not 1 <= len(keys) <= 36000 or not plan['targets']:
        raise ValueError('invalid saved input')
    folder.mkdir()
    save(folder / 'input.json', plan)
    log = folder / 'core.log'
    with log.open('wb') as stderr, subprocess.Popen(
            [runner, model, str(len(keys)), 'replay'], cwd=folder,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr) as proc:
        # A stalled core is an infrastructure error, never a successful timeout test.
        watchdog = threading.Timer(60, proc.kill)
        watchdog.start()
        try:
            proc.stdin.write(boots[model] + rom)
            result = observe(proc, plan, spec, folder)
            proc.stdin.close()
            if proc.wait() != 0:
                raise ValueError(f'core exited {proc.returncode}')
        finally:
            watchdog.cancel()
            if proc.poll() is None:
                proc.kill()
    check_log(model, log.read_bytes())
    save(folder / 'result.json', result)
    return result


def compare(expected, actual):
    if expected == actual:
        return
    for i, (a, b) in enumerate(zip(expected['events'], actual['events']), 1):
        if a != b:
            field = next(k for k in a if a[k] != b.get(k))
            raise ValueError(f'event {i} frame {a["frame"]} {field}: {a[field]} != {b.get(field)}')
    if len(expected['events']) != len(actual['events']):
        raise ValueError(f'event count: {len(expected["events"])} != {len(actual["events"])}')
    for field, value in expected['stop'].items():
        if value != actual['stop'].get(field):
            raise ValueError(f'stop frame {expected["stop"]["frame"]} {field}: '
                             f'{value} != {actual["stop"].get(field)}')
    raise ValueError('stop status or pending event mismatch; check result.json')


def restore(folder, cache, cfg, execute):
    folder = folder.resolve(strict=True)
    if not folder.is_relative_to(cache):
        raise ValueError('saved run must be under local/m02')
    plan = json.loads((folder / 'input.json').read_text())
    previous = json.loads((folder / 'result.json').read_text())
    if plan['environment'] != cfg:
        raise ValueError('saved core, firmware or ROM baseline changed')
    replayed = execute(plan, 'restored')
    compare(previous, replayed)
    return replayed


def require_hit(model, result):
    if result['status'] != 'hit':
        raise ValueError(f'{model}: timeout@{result["stop"]["frame"]}, waiting for {result["pending"]}')


def verify(args):
    cfg, cache, archive, boots, rom = load_inputs()
    out = Path(tempfile.mkdtemp(prefix='replay-', dir=cache))
    try:
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            runner = compile_runner(Path(tmp), archive, cfg['sameboy'])

            def execute(plan, label):
                model = plan['model']
                if model not in boots:
                    raise ValueError('unknown model')
                return run(runner, out / f'{model}-{label}', plan, boots, rom)

            if args.restore:
                result = restore(args.restore, cache, cfg, execute)
                summary = f'1/1 reproduced {result["status"]}@{result["stop"]["frame"]}'
            else:
                case = json.loads((args.case or ROOT / 'tests/title-replay.json').read_text())
                for model in boots:
                    plan = plan_for(case, model, cfg, args.timeout_test)
                    first = execute(plan, '1')
                    frames = case['expected'][model]
                    if args.timeout_test:
                        frames = frames[:-1]
                        if first['status'] != 'timeout' or first['stop']['frame'] != case['timeout_test']:
                            raise ValueError(f'{model}: expected controlled timeout')
                        restore(out / f'{model}-1', cache, cfg, execute)
                    else:
                        require_hit(model, first)
                        compare(first, execute(plan, '2'))
                    actual = [hit['frame'] for hit in first['events']]
                    if actual != frames:
                        raise ValueError(f'{model}: expected {frames}, got {actual}')
                summary = '2/2 timeout reproductions' if args.timeout_test else '2/2 replay pairs'
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f'replay: {exc}; evidence {out.relative_to(ROOT)}') from exc
    print(f'PASS {summary}; {out.relative_to(ROOT)}')
