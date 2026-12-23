"""Static event roots and control flow for the registered 0C..0F segment."""
from collections import Counter
import hashlib
import json
import struct
from bisect import bisect_right

from .build_rom import ROOT
from .cold_boot import checked

BASE = 0x30000


def word(data, at):
    return struct.unpack_from('<H', data, at)[0]


def directory(data):
    # 01:6B22: unsigned map byte, doubled in HL. Four header bytes then a zero list.
    slots = struct.unpack_from('<256H', data)
    starts = sorted(set(slots) - {0}) + [len(data)]
    limits = dict(zip(starts, starts[1:]))
    maps = {}
    for number, header in enumerate(slots):
        if not header:
            continue
        end = limits[header]
        table = data.find(b'\0', header+4, end)+1
        if header < 512 or not table or table+2 > end:
            raise ValueError(f'map {number:02X}: invalid header')
        first = word(data, table)
        if not table < first < end or (first-table) % 2:
            raise ValueError(f'map {number:02X}: invalid pointer boundary')
        roots = [word(data, i) for i in range(table, first, 2)]
        if len(roots) > 255 or any(not first <= x < end for x in roots):
            raise ValueError(f'map {number:02X}: pointer outside map')
        maps[number] = (header, table, roots, end)
    return maps


# Width includes opcode. Only handlers with known cursor effects belong here.
WIDTH = {0x0a: 2, 0x0b: 2, 0x0c: 2, 0x0d: 2, 0x50: 2, 0x51: 2,
         0x58: 2, 0x59: 2, 0x5a: 3, 0x5b: 1, 0x5c: 2, 0x5e: 3,
         0x61: 2, 0x63: 2, 0x64: 3, 0x65: 3, 0x66: 2, 0x67: 2,
         0x68: 2, 0x69: 2, 0x6a: 2, 0x6b: 2, 0x6c: 2, 0x6d: 3, 0x6f: 1}
for high, width in ((2, 1), (4, 2), (7, 2), (8, 1), (9, 1), (10, 3),
                    (11, 3), (12, 2), (13, 3)):
    WIDTH.update(dict.fromkeys(range(high*16, high*16+16), width))


def walk(data, maps, number, event):
    _, table, roots, _ = maps[number]
    root = roots[event-1]
    regions = sorted((v[2][0], v[3]) for v in maps.values())
    result = dict(id=f'M{number:02X}-E{event:02X}', pointer=table+2*(event-1), entry=root)
    edges, spans, gaps = set(), set(), set()
    # State carries return stack, conditional-list base and counted-loop head.
    todo = [(root, (), None, None)]
    seen = set()
    while todo:
        state = todo.pop()
        if state in seen:
            continue
        seen.add(state)
        pc, stack, switch, loop = state
        # A relative call may share code from a different map, not its table.
        region = bisect_right(regions, (pc, len(data)+1))-1
        end = regions[region][1] if region >= 0 else 0
        if pc >= end:
            gaps.add((pc, 'outside-map'))
            continue
        op = data[pc]

        def follow(kind, dest, calls=stack, case=switch, repeat=loop):
            edges.add((pc, kind, dest))
            todo.append((dest, calls, case, repeat))

        def relative(at):
            return (at + word(data, at)) & 0xffff

        def need(stop):
            if stop > end:
                raise ValueError('truncated')

        try:
            if op in WIDTH:
                need(pc+WIDTH[op])
                todo.append((pc+WIDTH[op], stack, switch, loop))
            elif op in (0x00, 0x54):
                edges.add((pc, 'exit' if op == 0x54 else 'handler-6A18', -1))
            elif op in (2, 4):
                need(pc+3)
                if op == 2 and len(stack) >= 4:
                    raise ValueError('call-depth')
                follow('call' if op == 2 else 'jump', relative(pc+1),
                       stack+(pc+3,) if op == 2 else stack)
            elif op == 3:
                if not stack:
                    raise ValueError('return-without-caller')
                follow('return', stack[-1], stack[:-1])
            elif op == 5:
                need(pc+3)
                target, index = data[pc+1], data[pc+2] or 1
                if target not in maps or index > len(maps[target][2]):
                    raise ValueError('map-target')
                edges.add((pc, f'map:M{target:02X}-E{index:02X}', maps[target][2][index-1]))
            elif op == 6:
                # 7C10..7C68 consumes an action directory. Its actor-local
                # bytecode has a different interpreter; do not scan it as events.
                need(pc+2)
                base = pc+2
                pos = base
                while pos < end and data[pos] != 255:
                    need(pos+2)
                    actor = base+data[pos+1]
                    if actor >= end or data[pos] > 16:
                        raise ValueError('actor-range')
                    edges.add((pos, f'actor:{data[pos]:02X}', actor))
                    gaps.add((actor, 'actor-stream'))
                    pos += 2
                need(pos+1)
                if base+data[pc+1] <= pos:
                    raise ValueError('actor-resume')
                follow('after-actors', base+data[pc+1])
            elif op == 7:
                base = pc+3
                pos = base
                while True:
                    need(pos+4)
                    cond, delta = word(data, pos), word(data, pos+2)
                    if cond == 0xffff:
                        if delta:
                            follow('default', (base+delta) & 0xffff, case=base)
                        else:
                            follow('default', (base+word(data, pc+1)) & 0xffff, case=None)
                        break
                    follow(f'case:{cond:04X}', (base+delta) & 0xffff, case=base)
                    pos += 4
            elif op in (8, 9):
                if switch is None:
                    raise ValueError('case-without-base')
                dest = switch-3 if op == 9 else (switch+word(data, switch-2)) & 0xffff
                follow('retry' if op == 9 else 'end-case', dest, case=None)
            elif op == 0x0e:
                pos = pc+1
                while pos < end and data[pos]:
                    need(pos+3)
                    idx, a, b = data[pos:pos+3]
                    if idx > len(roots):
                        raise ValueError('trigger-target')
                    edges.add((pos, f'trigger:{a:02X}:{b:02X}:E{idx:02X}', roots[idx-1]))
                    pos += 3
                need(pos+1)
                follow('after-triggers', pos+1)
            elif 0x10 <= op < 0x20:
                if op == 0x10:
                    if loop is None:
                        raise ValueError('loop-without-head')
                    follow('repeat', loop)
                    follow('done', pc+1, repeat=None)
                elif loop is None:
                    follow(f'count:{op & 15}', pc+1, repeat=pc+1)
                else:
                    raise ValueError('nested-loop')
            elif 0x30 <= op <= 0x3f:
                need(pc+4)
                flag = (op & 7)*256 + data[pc+1]
                follow(f'flag:{flag:03X}={int(bool(op & 8))}', relative(pc+2))
                follow(f'flag:{flag:03X}={int(not (op & 8))}', pc+4)
            elif op == 0x55:
                need(pc+9)
                for i in range(4):
                    follow(f'direction:{i}', relative(pc+1+i*2))
            elif op == 0x56:
                need(pc+3)
                follow('carry', relative(pc+1))
                follow('no-carry', pc+3)
            elif op in (0x52, 0x57, 0x5d, 0x5f):
                marker = 0x7f if op in (0x57, 0x5f) else 0
                stop = data.find(bytes([marker]), pc+1, end)
                if stop < 0:
                    raise ValueError('missing-terminator')
                if marker:
                    spans.add((pc, stop))
                todo.append((stop+1, stack, switch, loop))
            elif op == 0x53:
                pos = pc+1
                while pos < end and data[pos] != 255:
                    need(pos+5)
                    pos += 7 if data[pos+4] & 8 else 5
                need(pos+1)
                todo.append((pos+1, stack, switch, loop))
            elif op == 0x60:
                need(pc+2)
                sub = data[pc+1]
                if sub >= 13 or sub == 10:
                    target = 0x22a00 if sub == 10 else 0x21e00
                    edges.add((pc, f'alternate-rom:{target:05X}', -1))
                    raise ValueError('alternate-segment')
                todo.append((pc+2, stack, switch, loop))
            else:
                raise ValueError(f'unknown-{op:02X}')
        except ValueError as exc:
            gaps.add((pc, str(exc)))
    result['edges'] = sorted(edges)
    result['text'] = sorted(spans)
    result['gaps'] = [{'id': f"Q-{result['id']}-{pc:04X}-{reason}", 'at': pc, 'reason': reason}
                      for pc, reason in sorted(gaps)]
    return result


def original():
    info = json.loads((ROOT/'data/original.json').read_text())
    return checked('original', (ROOT/info['path']).read_bytes(), info['sha256'])


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def examples(data, maps):
    """Rebuild the natural trace independently, not just the inline range."""
    ref = json.loads((ROOT/'data/village-entry.json').read_text())
    row = walk(data, maps, 3, 9)
    if row['text'] != [(0xee7, 0xf07)] or row['gaps']:
        raise ValueError('M03-E09: wrong inline span')
    start, stop = row['text'][0]
    reads = [row['pointer'], row['pointer']+1]
    refs = []
    for i in range(row['entry'], stop+1):
        reads.append(i)
        if i > start and data[i] > 0x80:
            slot = 0x200+2*(data[i]-0x80)
            address = word(data, slot)
            refs.append([i, slot, address, data[address]])
            reads.extend([slot, slot+1, *range(address, address+1+data[address])])
    packed = b''.join(struct.pack('<BHB', 12+p//0x4000, 0x4000+p%0x4000, data[p]) for p in reads)
    if digest(packed) != ref['reads_sha256'] or len(reads) != ref['reads']:
        raise ValueError('M03-E09: natural trace mismatch')
    direct = walk(data, maps, 3, 5)
    false = walk(data, maps, 15, 9)
    if (not direct['text'] or direct['text'][0][0] != direct['entry'] or data[direct['entry']] != 87
            or data[false['pointer']] != 87 or false['entry'] != 0x1e57):
        raise ValueError('pointer classification failed')
    return dict(inline=[row['id'], start, stop], macro_refs=refs, reads_sha256=digest(packed),
                event_pointer=[direct['id'], direct['pointer'], direct['entry']],
                false_hit=[false['id'], false['pointer'], false['entry']])


def serialize(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'))+'\n').encode()


def export(rom):
    data = rom[BASE:]
    maps = directory(data)
    groups = {f'{b:02X}': [] for b in range(12, 16)}
    expected = set()
    pointers, inline, other = set(), set(), set()
    counts = Counter()
    for number, (header, table, roots, end) in maps.items():
        batch = groups[f'{12+header//0x4000:02X}']
        expected.update(range(table, roots[0], 2))
        pointers.update(range(table, roots[0]))
        batch.append(dict(map=number, header=header, table=table, end=end, count=len(roots)))
        for event in range(1, len(roots)+1):
            row = walk(data, maps, number, event)
            batch.append(row)
            for p, _ in row['text']:
                (inline if data[p] == 0x57 else other).add(p)
            counts.update(g['reason'] for g in row['gaps'])
    rows = [x for batch in groups.values() for x in batch if 'id' in x]
    found = {x['pointer'] for x in rows}
    if expected != found or len(found) != len(rows) or len({x['id'] for x in rows}) != len(rows):
        raise ValueError('missing or duplicate event roots')
    hits = {i for i, b in enumerate(data) if b == 0x57}
    if inline & pointers:
        raise ValueError('conflicting pointer and inline roles')
    files = {f'{group}.jsonl': b''.join(map(serialize, batch)) for group, batch in groups.items()}
    index = dict(version=1, rom_sha256=digest(rom), base=BASE, scope='map directory 0C..0F; static only',
                 evidence='reports/v0.3.0/M03-02.03.md', examples=examples(data, maps),
                 empty_slots=sorted(set(range(256))-maps.keys()), maps=len(maps), events=len(rows),
                 missing=sorted(expected-found), extra=sorted(found-expected), gaps=dict(counts),
                 raw_57=len(hits), inline_57=len(inline), other_5f=sorted(other),
                 pointer_bytes_57=sorted(hits & pointers),
                 candidates={f'Q-57-{p:04X}': p for p in sorted(hits-inline-pointers)},
                 groups={k: dict(sha256=digest(files[k+'.jsonl']),
                                 maps=[x['map'] for x in v if 'map' in x],
                                 events=sum('id' in x for x in v)) for k, v in groups.items()})
    files['index.json'] = (json.dumps(index, indent=2, sort_keys=True)+'\n').encode()
    return files, index


def verify_maps(create=False):
    files, index = export(original())
    folder = ROOT/'data/map-events'
    if folder.resolve() != folder:
        raise ValueError('unexpected export path')
    if create:
        folder.mkdir()
        for name, blob in files.items():
            with (folder/name).open('xb') as out:
                out.write(blob)
    if {p.name for p in folder.iterdir()} != set(files):
        raise ValueError('unexpected map event file set')
    for name, blob in files.items():
        if (folder/name).read_bytes() != blob:
            raise ValueError(f'{name}: static event export differs')
    print(f"PASS {index['maps']} maps, {index['events']} entries, missing=0, extra=0; "
          f"gaps={index['gaps']}, candidates={len(index['candidates'])}; index={digest(files['index.json'])}")
