"""Check scene markers and every intervening frame of the locked original route."""
import hashlib
import json
import mmap
from pathlib import Path
import struct
import subprocess
import tempfile

from .cold_boot import ROOT, checked, check_log, compile_runner, load_inputs
from .route import digest, inputs

# Same wire format as route.py: VRAM, OAM, IO, HRAM, registers, WRAM, RGBX.
HEADER = struct.calcsize('<8192s160s128s127s12s8192s')
CONTEXT = 8192 + 160 + 128 + 0x2a
STATE = HEADER - 4096


class Frames:
    def __init__(self, data, size):
        self.data, self.size = data, size
        self.count, tail = divmod(len(data)-8196, size)
        if tail or self.count < 1 or data[-8196:-8192] != struct.pack('<I', 8192):
            raise ValueError('invalid timing stream')

    def pixels(self, i):
        return self.data[(i-1)*self.size+HEADER:i*self.size]

    def state(self, i):
        a = (i-1)*self.size
        return self.data[a+STATE:a+STATE+128] + self.data[a+CONTEXT:a+CONTEXT+5]

    def summary(self, i):
        s = self.state(i)
        return [i, s[128:].hex(), s[6], s[19], int.from_bytes(s[58:60], 'little'), s[60:66].hex()]


def edge(stream, frame, key):
    i = 2*(frame-1)
    if i < 2 or i >= len(stream) or stream[i-2] or stream[i] != 1 << 'RLUDABST'.index(key):
        raise ValueError(f'expected {key} edge at {frame}')


def first_marker(frames, start, end, fingerprint):
    for i in range(start-1, end+1):
        if digest(frames.pixels(i)) == fingerprint:
            return i
    raise ValueError(f'missing marker in {start}..{end}')


def measure(frames, stream, events, model, phase, targets):
    rows = {}
    for scene, event, key, a, b, c, d in events:
        if event.startswith('load-') != (phase == 'restart'):
            continue
        start, stop = (a, b) if model == 'dmg' else (c, d)
        edge(stream, start, key)
        name = f'{scene}.{event}'
        try:
            actual = first_marker(frames, start, stop, targets[name])
        except ValueError as exc:
            raise ValueError(f'{model}/{name}: {exc}') from exc
        if actual != stop:
            raise ValueError(f'{model}/{name}: expected {stop}, got {actual}')
        rows[name] = dict(key=key, delta=actual-start, before=frames.summary(start-1),
                          visible=frames.summary(actual), after=frames.summary(actual+1))
    return rows


def segment_digest(frames, start, stop):
    h = hashlib.sha256()
    for i in range(start, stop+1):
        h.update(frames.pixels(i))
        h.update(frames.state(i))
    return h.hexdigest()


def check_segment(model, phase, span, actual, expected):
    if actual != expected:
        raise ValueError(f'{model}/{phase}/{span}: pixel or state digest differs')


def segments(frames, events, model, phase):
    # Include all lead-in, automatic waits, redirects and post-close frames.
    end = 0
    index = 4 if model == 'dmg' else 6
    cuts = {e[index] for e in events if e[1].startswith('load-') == (phase == 'restart')}
    for stop in sorted(cuts | {frames.count}):
        yield f'{end+1}-{stop}', segment_digest(frames, end+1, stop)
        end = stop


def restored(frames):
    # The two-person party and purchased inventory must first appear together.
    for i in range(1, frames.count+1):
        s = frames.state(i)
        if s[6] == 1 and s[19] == 2 and s[58:66] == bytes.fromhex('0100010000050508'):
            return i
    raise ValueError('missing loaded party')


def align(base, shifted, config):
    anchor = restored(base)
    offset = restored(shifted) - anchor
    split = config['insert_after']
    if not 0 < offset <= config['max_offset'] or shifted.count != base.count + offset:
        raise ValueError(f'unexpected reload offset {offset}')
    raw = 0
    differences = {}
    for i in range(1, base.count+1):
        j = i if i <= split else i+offset
        if base.state(i) != shifted.state(j):
            raise ValueError(f'reload state mismatch {i}/{j}')
        x = base.pixels(i)
        raw += x != shifted.pixels(i)
        y = shifted.pixels(j)
        if x != y:
            differences[str(i)] = sum(u != v for u, v in zip(memoryview(x).cast('I'), memoryview(y).cast('I')))
    return dict(anchor=anchor, offset=offset, raw=raw, differences=differences)


def collect(runner, model, boot, rom, folder, case, config):
    folder.mkdir()
    battery = b''
    streams = {}
    for phase in ('new', 'restart', 'shift'):
        steps = case['new' if phase == 'new' else 'restart']
        stream, _ = inputs(steps, case['wait_before'].get(model, {}))
        if phase == 'shift':
            at = config['insert_after']*2
            stream[at:at] = bytes(2*config['delay'])
        stream[1::2] = b'\1' * (len(stream)//2)
        streams[phase] = stream
        payload = boot + rom + struct.pack('<I', len(battery)) + battery + stream
        path = folder / phase
        with path.open('xb') as out:
            result = subprocess.run([runner, model, str(len(stream)//2), 'route'], cwd=folder,
                                    input=payload, stdout=out, stderr=subprocess.PIPE, timeout=120)
        result.check_returncode()
        check_log(model, result.stderr)
        if phase == 'new':
            with path.open('rb') as src:
                src.seek(-8192, 2)
                battery = src.read()
            checked('first slot', battery, config['battery_sha256'])
    return streams


def verify_model(model, folder, spec, streams, rules, ref, log):
    size = HEADER + spec['width']*spec['height']*4
    rows = {}
    for phase in ('new', 'restart'):
        with (folder / phase).open('rb') as fd, mmap.mmap(fd.fileno(), 0, access=mmap.ACCESS_READ) as data:
            frames = Frames(data, size)
            if frames.count*2 != len(streams[phase]):
                raise ValueError('incorrect frame count')
            rows.update(measure(frames, streams[phase], rules['events'], model, phase, ref['markers']))
            for span, actual in segments(frames, rules['events'], model, phase):
                check_segment(model, phase, span, actual, ref[phase][span])
            if phase == 'restart':
                with (folder / 'shift').open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as other:
                    result = align(frames, Frames(other, size), rules['alignment'])
                if result != ref['control']:
                    raise ValueError(f'{model}: unexpected alignment result {result}')
    log.write_text(json.dumps(dict(events=rows, control=result), indent=2)+'\n')


def verify_timing(fault_test=False):
    cfg, cache, archive, boots, rom = load_inputs()
    case = json.loads((ROOT / 'tests/route.json').read_text())
    rules = json.loads((ROOT / 'data/timing.json').read_text())
    refs = json.loads((ROOT / 'tests/timing.json').read_text())
    checked('timing original', rom, rules['rom_sha256'])
    checked('route inputs', (ROOT / 'tests/route.json').read_bytes(), refs['route_sha256'])
    checked('timing rules', (ROOT / 'data/timing.json').read_bytes(), refs['rules_sha256'])
    evidence = Path(tempfile.mkdtemp(prefix='timing-', dir=cache))
    if fault_test:
        from .faults import snapshot, verify_faults, verify_sources
        before = snapshot(cache)
    try:
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            runner = compile_runner(Path(tmp), archive, cfg['sameboy'])
            for model, boot in boots.items():
                with tempfile.TemporaryDirectory(dir=cache) as work:
                    folder = Path(work) / model
                    streams = collect(runner, model, boot, rom, folder, case, rules['alignment'])
                    verify_model(model, folder, cfg['models'][model], streams, rules, refs[model],
                                 evidence / f'{model}.json')
                    if fault_test:
                        verify_faults(model, folder, cfg, refs[model], runner, boots, rom, evidence,
                                      rules['alignment']['battery_sha256'])
    except (subprocess.SubprocessError, KeyError, ValueError) as exc:
        raise ValueError(f'{exc}; {evidence.relative_to(ROOT)}') from exc
    finally:
        if fault_test:
            verify_sources(before, cache, evidence, rules['rom_sha256'])
    if fault_test:
        print('PASS 6/6 rejected glyph, state and timeout; original and battery sources unchanged')
    print(f'PASS 12/12 DMG/SGB; delayed control 2/2 aligned, pixel verdict FAIL as expected '
          f'(DMG 2, SGB 3 frames); {evidence.relative_to(ROOT)}')
