"""Cross-reference natural consumers against frozen physical sources, not translated content."""
from collections import Counter, defaultdict
import json
import struct

from .event_codec import audit, BASE, TABLE
from .events import reads
from .map_events import original
from .rom_address import to_offset
from .route import digest, inputs
from .windows import capture, INVENTORY, ROOT, route

OUT = ROOT/'data/event-crosscheck.jsonl'


def scripts(rows, rom):
    # A dispatch, not a byte search, opens a stream. Check even non-text reads.
    reads(rows, rom)
    current = last = pending = None
    for frame, bank, pc, _, af, _, _, hl, _ in rows:
        if pc in (0x6e88, 0x76af):
            if pc == 0x76af and current is not None and op == 0x5f:
                continue  # per-character loop
            op = 0x57 if pc == 0x6e88 else 0x5f
            if current is not None or last is None or rom[last] != op:
                raise ValueError(f'frame {frame}: bad event entry')
            start, begin, current = last, frame, last+1
        elif pc == 0x2031:
            last = to_offset(bank & 31, hl)
            if current is None:
                continue
            if last != current:
                if not BASE+TABLE['base'] <= last < BASE+TABLE['end']:
                    raise ValueError(f'frame {frame}: broken event cursor {last:X}')
                continue
            if rom[last] == 127:
                yield begin, start, last-start+1, f'{op:02X}'
                current = None
            else:
                current += 1
        elif pc == 0x174e:
            if current is None or op != 0x57 or pending is not None:
                raise ValueError(f'frame {frame}: unassigned fetch')
            pending = frame
        elif pc == 0x1751:
            if pending is not None and rom[last] != af >> 8:
                raise ValueError(f'frame {frame}: wrong dispatch value')
            pending = None
    if current is not None or pending is not None:
        raise ValueError('incomplete event')


def lists(rows, rom):
    stream = [r for r in rows if r[2] in (0x1934, 0x1935)]
    if len(stream) % 2:
        raise ValueError('unpaired list read')
    group = []
    for i in range(0, len(stream), 2):
        frame, bank, pc, hl, _, _, ret = stream[i]
        after = stream[i+1]
        if (pc, after[2], after[3], after[1], after[6]) != (0x1934, 0x1935, hl+1, bank, ret):
            raise ValueError(f'frame {frame}: invalid list read')
        value = after[4] >> 8
        if hl < 0x8000:
            source = f'{bank & 31 if hl >= 0x4000 else 0:02X}:{hl:04X}'
            if rom[to_offset(int(source[:2], 16), hl)] != value:
                raise ValueError(f'frame {frame}: list ROM mismatch')
        elif 0xc000 <= hl < 0xe000:
            source = f'WRAM:{hl:04X}'
        else:
            raise ValueError(f'frame {frame}: unknown source')
        if group and (f'{ret:04X}' != group[0][2] or (hl != prev+1 and not (prev_value == 0xff and hl == prev+3))):
            raise ValueError(f'frame {frame}: unexplained list jump')
        group.append((frame, source, f'{ret:04X}'))
        prev, prev_value = hl, value
        if value == 127:
            yield group
            group = []
    if group:
        raise ValueError('unterminated list')


def inventory(folder, rom):
    frozen, _ = audit(rom)
    if frozen != (ROOT/'data/event-roundtrip.jsonl').read_bytes():
        raise ValueError('static inventory changed')
    header, *records = map(json.loads, frozen.splitlines())
    static = {(pos, n): (key, roots) for key, pos, n, _, roots in records if roots}
    if len(static) != header['stats']['end']:
        raise ValueError('duplicate or missing static extent')
    anchors = {tuple(sample): key for key, item in INVENTORY['entries'].items() for sample in item['samples']}
    hits = defaultdict(list)
    counts = Counter()
    output = []
    signatures = {}
    restart = json.loads((ROOT/'tests/route.json').read_text())['restart']
    for model in ('dmg', 'sgb'):
        seen = set()
        for phase, frames in [('new', route(model)[1]), ('restart', inputs(restart, {})[1])]:
            path = folder/model/('' if phase == 'new' else phase)
            ev, win = [(path/(file+'.bin')).read_bytes() for file in ('events', 'windows')]
            prefix = f'{model}-{phase}'
            signatures[prefix] = [digest(ev), digest(win)]

            def stage(frame):
                return next(k for k, end in frames.items() if frame <= end)

            for i, (frame, pos, length, op) in enumerate(scripts(list(struct.iter_unpack('<9H', ev)), rom)):
                key = f'{prefix}-E{i:03}'
                match = static.get((pos, length))
                if match:
                    hits[match[0]].append(key)
                kind = 'matched' if match else 'event-only'
                counts[kind] += 1
                output.append(dict(id=key, kind=kind, stage=stage(frame), frame=frame, offset=pos,
                                   length=length, op=op, ref=match[0] if match else None))
            for i, group in enumerate(lists(struct.iter_unpack('<7H', win), rom)):
                frame, source, ret = group[0]
                samples = {(stage(f), addr, call) for f, addr, call in group} & anchors.keys()
                seen.update(samples)
                kind = 'buffer' if source.startswith('WRAM') else 'list-rom'
                counts[kind] += 1
                output.append(dict(id=f'{prefix}-L{i:03}', kind=kind, stage=stage(frame), frame=frame,
                                   source=source, ret=ret, reads=len(group), last=group[-1][1],
                                   anchors=sorted({anchors[s] for s in samples})))
        if seen != anchors.keys():
            raise ValueError(f'{model}: missing window anchors {anchors.keys()-seen}')
    by_root = defaultdict(list)
    for (pos, n), (key, roots) in static.items():
        for root in roots:
            by_root[root].append(key)
        kind = 'observed' if hits[key] else 'not-observed'
        counts[kind] += 1
        counts['shared'] += int(len(roots) > 1)
        output.append(dict(id=key, kind=kind, offset=pos, length=n, roots=roots, hits=hits[key]))
    index = json.loads((ROOT/'data/map-events/index.json').read_text())
    for group in ('0C', '0D', '0E', '0F'):
        for row in map(json.loads, (ROOT/f'data/map-events/{group}.jsonl').read_bytes().splitlines()):
            if 'id' not in row:
                continue
            refs = by_root.pop(row['id'], [])
            if len(refs) != len(row['text']):
                raise ValueError(f"{row['id']}: inconsistent root references")
            if not refs:
                counts['no-text-root'] += 1
                output.append(dict(id=row['id'], kind='no-text-root', offset=BASE+row['entry']))
            for gap in row.get('gaps', []):
                output.append(dict(id=gap['id'], kind='pending', offset=BASE+gap['at']))
                counts['pending'] += 1
    for key, at in index['candidates'].items():
        output.append(dict(id=key, kind='candidate', offset=BASE+at))
        counts['candidate'] += 1
    if by_root:
        raise ValueError('unresolved root references')
    if len({x['id'] for x in output}) != len(output):
        raise ValueError('duplicate crosscheck ID')
    meta = dict(schema=1, rom=digest(rom), static=digest(frozen), traces=signatures,
                windows=digest((ROOT/'data/windows.json').read_bytes()), title=INVENTORY['title'],
                evidence='reports/v0.3.0/M03-05.md', counts=counts)
    return b''.join((json.dumps(x, sort_keys=True, separators=(',', ':'))+'\n').encode() for x in [meta, *output])


def check(create=False):
    result = inventory(capture(True), original())
    if create:
        with OUT.open('xb') as f:
            f.write(result)
    if OUT.read_bytes() != result:
        raise ValueError('crosscheck inventory differs')
    print('PASS', json.loads(result.splitlines()[0])['counts'], digest(result))
