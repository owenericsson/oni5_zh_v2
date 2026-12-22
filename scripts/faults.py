"""M02-06: test the production verdicts with isolated, single-frame changes."""
import json
import mmap

from . import replay
from .cold_boot import ROOT, checked, png
from .timing import Frames, HEADER, STATE, check_segment, digest, segment_digest


def snapshot(cache):
    return {str(p.relative_to(cache)): digest(p.read_bytes())
            for p in sorted(cache.glob('route-*/*/slot.sav')) if p.is_file()}


def verify_sources(before, cache, evidence, expected):
    after = snapshot(cache)
    original = digest((ROOT/'roms/original/oni5_original.gb').read_bytes())
    replay.save(evidence/'sources.json', dict(before=before, after=after, original=original))
    if before != after or original != expected:
        raise ValueError(f'source changed; see {evidence.relative_to(ROOT)}')


def rejection(check, expected):
    try:
        check()
    except ValueError as exc:
        if str(exc) != expected:
            raise
        return str(exc)
    raise ValueError(f'expected rejection missing: {expected}')


def replace_glyph(data, clean, width):
    # Replace the first visible character by the second, taken after it appears.
    x, y = (8, 16) if width == 160 else (56, 56)
    source = clean.pixels(15461)
    for row in range(y, y+8):
        pos = (row*width+x)*4
        start = (15454-1)*clean.size + HEADER + pos
        data[start:start+32] = source[pos+32:pos+64]
    return x, y


def differences(clean, candidate, start, stop, width):
    changes = []
    for i in range(start, stop+1):
        a, b = clean.pixels(i), candidate.pixels(i)
        if a != b:
            ix = [k for k, (u, v) in enumerate(zip(memoryview(a).cast('I'), memoryview(b).cast('I'))) if u != v]
            xs = [k % width for k in ix]
            changes.append(dict(frame=i, pixels=len(ix), box=[min(xs), ix[0]//width, max(xs), ix[-1]//width]))
        a, b = clean.state(i), candidate.state(i)
        if a != b:
            changes.append(dict(frame=i, state=[[j, u, v] for j, (u, v) in enumerate(zip(a, b)) if u != v]))
    return changes


def test_segment(fd, clean, model, spec, reference, kind, out):
    frame = 15454 if kind == 'glyph' else 22949
    span = next(s for s in reference if int(s.split('-')[0]) <= frame <= int(s.split('-')[1]))
    start, stop = map(int, span.split('-'))
    width = spec['width']
    with mmap.mmap(fd.fileno(), 0, access=mmap.ACCESS_COPY) as data:
        candidate = Frames(data, clean.size)
        if kind == 'glyph':
            x, y = replace_glyph(data, clean, width)
        else:
            data[(frame-1)*clean.size+STATE+58] = 20
        changes = differences(clean, candidate, start, stop, width)
        if len(changes) != 1 or changes[0]['frame'] != frame:
            raise ValueError(f'{model}/{kind}: not a single changed frame: {changes}')
        if kind == 'glyph':
            left, top, right, bottom = changes[0]['box']
            if not (x <= left <= right < x+8 and y <= top <= bottom < y+8):
                raise ValueError('change outside first glyph')
            for label, frames in [('clean', clean), ('wrong', candidate)]:
                (out/f'{model}-{label}.png').write_bytes(png(frames.pixels(frame), width, spec['height']))
        elif changes[0]['state'] != [[58, 21, 20]]:
            raise ValueError('unexpected money change')
        actual = segment_digest(candidate, start, stop)
        message = rejection(lambda: check_segment(model, 'new', span, actual, reference[span]),
                            f'{model}/new/{span}: pixel or state digest differs')
    check_segment(model, 'new', span, segment_digest(clean, start, stop), reference[span])
    return dict(error=message, changes=changes, expected=reference[span], actual=actual)


def verify_faults(model, folder, cfg, ref, runner, boots, rom, evidence, battery):
    spec = cfg['models'][model]
    size = HEADER + spec['width']*spec['height']*4
    results = {}
    with (folder/'new').open('rb') as fd, mmap.mmap(fd.fileno(), 0, access=mmap.ACCESS_READ) as data:
        clean = Frames(data, size)
        results['battery_before'] = digest(checked('battery before', data[-8192:], battery))
        for kind in ('glyph', 'money'):
            results[kind] = test_segment(fd, clean, model, spec, ref['new'], kind, evidence)
        case = json.loads((ROOT/'tests/title-replay.json').read_text())
        plan = replay.plan_for(case, model, cfg, True)
        first = replay.run(runner, evidence/f'{model}-timeout', plan, boots, rom)
        if first['status'] != 'timeout' or [e['frame'] for e in first['events']] != case['expected'][model][:-1]:
            raise ValueError(f'{model}: wrong timeout path')
        results['timeout'] = rejection(lambda: replay.require_hit(model, first),
                                       f'{model}: timeout@1286, waiting for transition')
        replay.restore(evidence/f'{model}-timeout', evidence, cfg,
                       lambda p, label: replay.run(runner, evidence/f'{model}-{label}', p, boots, rom))
        results['battery_after'] = digest(checked('battery after', data[-8192:], battery))
    replay.save(evidence/f'{model}-faults.json', results)
