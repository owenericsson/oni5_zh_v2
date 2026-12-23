"""Lossless source tokens, not a translation compiler or a ROM writer."""

from collections import Counter, defaultdict
import json
import struct

from .map_events import BASE, ROOT, digest, export, original, word


RULES = json.loads((ROOT/'data/event-codec.json').read_text())
GLYPHS = {int(k, 16)+i: ch for k, row in RULES['glyphs'].items() for i, ch in enumerate(row)}
CONTROLS = {int(op, 16): {int(k, 16): v for k, v in row.items()}
            for op, row in RULES['controls'].items()}
TABLE = RULES['table']
NAME = RULES['name']['code']
HERO = ('name', 'hero')


def alphabet(op):
    tokens = {b: ('glyph', ch) for b, ch in GLYPHS.items()}
    if op is not None:
        tokens.update({b: ('control', label) for b, label in CONTROLS[op].items()})
        tokens[NAME] = HERO
        tokens.update({NAME+i: ('macro', i) for i in range(1, TABLE['slots'])})
    return tokens


FORWARD = {op: alphabet(op) for op in [None, *CONTROLS]}
INVERSE = {op: {tok: b for b, tok in table.items()} for op, table in FORWARD.items()}
END = ('control', 'end')


def decode(raw, op, offset, key):
    result = []
    for i, code in enumerate(raw):
        token = FORWARD[op].get(code)
        if token is None:
            raise ValueError(f'{key} unknown ${code:02X} at ROM {offset+i:05X}')
        if token == END and i != len(raw)-1:
            raise ValueError(f'{key} early end at ROM {offset+i:05X}')
        result.append(token)
    if op is not None and (not result or result[-1] != END):
        raise ValueError(f'{key} missing end at ROM {offset+len(raw):05X}')
    return tuple(result)


def encode(tokens, op):
    if op is not None and (not tokens or tokens[-1] != END or END in tokens[:-1]):
        raise ValueError('invalid end marker')
    try:
        return bytes(INVERSE[op][token] for token in tokens)
    except KeyError as exc:
        raise ValueError(f'invalid token for this stream: {exc}') from exc


def expand(tokens, bodies, hero):
    # Presentation is deliberately separate from encoding the source references.
    for token in tokens:
        if token == HERO:
            yield from hero
        elif token[0] == 'macro':
            yield from bodies[token[1]]
        else:
            yield token


def compare(key, offset, before, after):
    if before != after:
        pos = next((i for i, (a, b) in enumerate(zip(before, after)) if a != b),
                   min(len(before), len(after)))
        raise ValueError(f'{key} difference at ROM {offset+pos:05X}: '
                         f'{before[pos:pos+1].hex() or "EOF"} vs {after[pos:pos+1].hex() or "EOF"}')


def audit(rom):
    if digest(rom) != RULES['rom']:
        raise ValueError('event codec requires registered original')
    files, index = export(rom)
    sources = defaultdict(set)
    for filename, blob in files.items():
        if (ROOT/'data/map-events'/filename).read_bytes() != blob:
            raise ValueError(f'stale event group {filename}')
        if filename.endswith('.jsonl'):
            for line in blob.splitlines():
                row = json.loads(line)
                for p, q in row.get('text', []):
                    sources[p, q].add(row['id'])

    data = rom[BASE:]
    rows, bodies, stats, used = [], {}, Counter(), set()
    cursor = TABLE['first']
    pointers = bytearray()

    def record(key, pos, raw, encoded, roots=()):
        compare(key, BASE+pos, raw, encoded)
        stats['bytes'] += len(raw)
        rows.append([key, BASE+pos, len(raw), digest(encoded), sorted(roots)])

    for slot in range(TABLE['slots']):
        key = f'DICT-{slot:02X}'
        at = TABLE['base']+2*slot
        if word(data, at) != cursor or not data[cursor] or cursor+1+data[cursor] > TABLE['end']:
            raise ValueError(f'{key} invalid pointer/count at ROM {BASE+at:05X}')
        pointers.extend(struct.pack('<H', cursor))
        raw = data[cursor:cursor+1+data[cursor]]
        tokens = decode(raw[1:], None, BASE+cursor+1, key)
        bodies[slot] = tokens
        rebuilt = bytes([len(tokens)])+encode(tokens, None)
        record(key, cursor, raw, rebuilt)
        cursor += len(rebuilt)
    if cursor != TABLE['end']:
        raise ValueError('dictionary boundary mismatch')
    pointers.extend(struct.pack('<H', 0))  # observed null slot, not a macro body
    record('POINTERS', TABLE['base'], data[TABLE['base']:TABLE['first']], pointers)

    for (p, q), roots in sorted(sources.items()):
        op = data[p]
        key = f'EV-{op:02X}-{p:04X}'
        if p < cursor or op not in CONTROLS or q >= len(data) or q <= p:
            raise ValueError(f'{key} overlapping or invalid extent')
        raw = data[p:q+1]
        tokens = decode(raw[1:], op, BASE+p+1, key)
        stats[f'events_{op:02X}'] += 1
        stats['root_links'] += len(roots)
        for kind, value in tokens:
            stats[value if kind == 'control' else kind] += 1
            if kind == 'macro':
                used.add(value)
        record(key, p, raw, bytes([op])+encode(tokens, op), roots)
        cursor = q+1
    if stats['events_57'] != index['inline_57'] or stats['events_5F'] != len(index['other_5f']):
        raise ValueError('event census mismatch')
    # Four observed pointer reads must select the same entries and counts.
    for ref, slot, target, count in index['examples']['macro_refs']:
        token = FORWARD[0x57][data[ref]]
        if (token[0] != 'macro' or TABLE['base']+2*token[1] != slot
                or word(pointers, slot-TABLE['base']) != target or len(bodies[token[1]]) != count):
            raise ValueError(f'macro observation mismatch at ROM {BASE+ref:05X}')
    stats.update(dictionary=len(bodies), used_slots=len(used), compared=len(rows))
    header = dict(schema=1, rom=RULES['rom'], codec=digest((ROOT/'data/event-codec.json').read_bytes()),
                  scope=digest(files['index.json']), stats=stats, differences=0, missing=0,
                  fields=['id', 'rom_offset', 'length', 'equal_sha256', 'roots'])
    return ''.join(json.dumps(x, sort_keys=True, separators=(',', ':'))+'\n'
                   for x in [header, *rows]).encode(), stats


def verify_names(snapshot, trace):
    if len(snapshot) != 1286 or digest(snapshot[:-6]) != RULES['font_sha256']:
        raise ValueError('unexpected font sample')
    name = snapshot[-6:]
    if name[0] != len(name)-1:
        raise ValueError('unexpected natural name length')
    hero = decode(name[1:], None, 0xd001, 'WRAM-name')
    display = tuple(expand((HERO,), {}, hero))
    if ''.join(ch for _, ch in display) != 'こがねまる':
        raise ValueError('unexpected natural hero glyphs')
    expected = encode(display, None)
    samples = list(struct.iter_unpack('<5H', trace))
    width = 2*len(expected)+1
    if len(samples) != width*19:
        raise ValueError('unexpected name trace length')
    for start in range(0, len(samples), width):
        for i, b in enumerate(expected):
            first, read = samples[start+2*i:start+2*i+2]
            if (first[1] != 0x1741 or first[4] != 0xd001+i or first[3] >> 8 != len(expected)-i
                    or read[1] != 0x1743 or read[4] != 0xd002+i or read[2] >> 8 != b):
                raise ValueError(f'name read mismatch at frame {read[0]} index {i}')
        if samples[start+width-1][1] != 0x174c:
            raise ValueError('missing name return')
    return len(samples)//width


def check_codec(create=False, trace=False):
    result, stats = audit(original())
    path = ROOT/'data/event-roundtrip.jsonl'
    if create:
        with path.open('xb') as out:
            out.write(result)
    if path.read_bytes() != result:
        raise ValueError('round-trip inventory differs')
    print(f'PASS {dict(stats)} differences=0 sha256={digest(result)}')
    if trace:
        from .events import capture
        folder = capture(codec=True)
        for model in ('dmg', 'sgb'):
            snapshot = (folder/model/'font-name.bin').read_bytes()
            raw = (folder/model/'names.bin').read_bytes()
            count = verify_names(snapshot, raw)
            print(f'PASS {model} {count} hero expansions snapshot={digest(snapshot)} trace={digest(raw)}')
