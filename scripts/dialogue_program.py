"""Host-only $57 compiler: bounded expansion and offset-keyed relocation image."""
import json
import struct
from dataclasses import dataclass

from .event_codec import CONTROLS, END, HERO, INVERSE, NAME, TABLE, decode
from .glyph_index import compile_runs
from .inline_dialogue import OP, source_span
from .map_events import BASE, ROOT, digest, original

# Physical source offset, offset in the separate host image, byte length, resume offset.
ENTRY = struct.Struct('<IIII')


@dataclass(frozen=True)
class Record:
    key: str
    start: int
    end: int
    tokens: tuple
    edges: tuple


def parse(case, rom, macros):
    key = case['id']
    start, end, raw, path = source_span(case, rom)
    if raw[0] != OP:
        raise ValueError(f'{key}: not a $57 event')
    native = decode(raw[1:], OP, start+1, key)
    tokens = []
    for item in case['tokens']:
        if isinstance(item, str) and item:
            tokens.extend(('glyph', c) for c in item)
            continue
        if not isinstance(item, dict) or len(item) != 1:
            raise ValueError(f'{key}: invalid token {item!r}')
        kind, value = next(iter(item.items()))
        if kind == 'macro':
            if (type(value) is not int or not 1 <= value < TABLE['slots']
                    or not isinstance(macros.get(str(value)), str) or not macros[str(value)]):
                raise ValueError(f'{key}: unsupported macro {value}')
        elif kind not in ('control', 'name') or not isinstance(value, str):
            raise ValueError(f'{key}: unsupported token {item}')
        tokens.append((kind, value))
    def structure(seq):
        return [t for t in seq if t[0] != 'glyph']
    if structure(tokens) != structure(native) or tokens[-1] != END:
        raise ValueError(f'{key}: changed control, name or macro sequence')
    edges = tuple((kind, dest) for pc, kind, dest in path['edges'] if pc == end-BASE)
    return Record(key, start, end, tuple(tokens), edges)


def layout(record, hero, macros):
    """Expected text at each control, before encoding; no implicit pagination."""
    events, row, text = [], 1, ''
    for kind, value in record.tokens:
        if kind == 'control':
            events.append((value, text))
            text = ''
            if value == 'line':
                row += 1
                if row > 2:
                    raise ValueError(f'{record.key}: third line without reset')
            elif value in ('clear-reset', 'wait-reset'):
                row = 1
            continue
        if kind == 'name':
            text += hero
        elif kind == 'macro':
            text += macros[str(value)]
        else:
            text += value
        if len(text) > 12:
            raise ValueError(f'{record.key}: width {len(text)} > 12 at row {row}')
    return events


def encode_record(record, chars):
    # Same one-byte literal space as the inline probe, extended only up to $3E.
    return bytes([OP]+[chars[v] if k == 'glyph' else INVERSE[OP][k, v]
                       for k, v in record.tokens])


def relocate(records, streams):
    ordered = sorted(records, key=lambda r: r.start)
    directory, body = bytearray(), bytearray()
    last = 0
    for record in ordered:
        stream = streams[record.key]
        if record.start < last or record.end <= record.start:
            raise ValueError(f'{record.key}: overlapping source')
        if len(stream) <= record.end-record.start:
            raise ValueError(f'{record.key}: expected overlength probe')
        directory.extend(ENTRY.pack(record.start, ENTRY.size*len(ordered)+len(body),
                                    len(stream), record.end))
        body.extend(stream)
        last = record.end
    return bytes(directory+body)


def read_directory(image, records):
    cursor = ENTRY.size*len(records)
    entries = {}
    for i, record in enumerate(sorted(records, key=lambda r: r.start)):
        if len(image) < (i+1)*ENTRY.size:
            raise ValueError(f'{record.key}: truncated directory')
        start, offset, length, resume = ENTRY.unpack_from(image, i*ENTRY.size)
        if (start != record.start or resume != record.end or offset != cursor
                or length < 2 or offset+length > len(image) or image[offset] != OP):
            raise ValueError(f'{record.key}: invalid relocation or return')
        cursor = offset+length
        entries[start] = (offset+1, cursor, resume)
    if cursor != len(image):
        raise ValueError(f'{records[-1].key}: trailing relocation bytes')
    return entries


def execute(record, image, entries, alphabet, name, bodies):
    """Dispatch by original PC, consume the relocated stream and return via its table."""
    pos, limit, resume = entries[record.start]
    text, events, tokens = '', [], []
    while pos < limit:
        code = image[pos]
        pos += 1
        if code in CONTROLS[OP]:
            action = CONTROLS[OP][code]
            tokens.append(('control', action))
            events.append((action, text))
            text = ''
            if action == 'end':
                if pos != limit or tuple(tokens) != record.tokens:
                    raise ValueError(f'{record.key}: stream mismatch or early end')
                return events, resume
        elif code in alphabet:
            tokens.append(('glyph', alphabet[code]))
            text += alphabet[code]
        else:
            if code == NAME:
                tokens.append(HERO)
                block = name
            elif code-NAME in bodies:
                tokens.append(('macro', code-NAME))
                block = bodies[code-NAME]
            else:
                raise ValueError(f'{record.key}: unknown code ${code:02X}')
            if not block or block[0] != len(block)-1 or any(b not in alphabet for b in block[1:]):
                raise ValueError(f'{record.key}: invalid expansion')
            text += ''.join(alphabet[b] for b in block[1:])
    raise ValueError(f'{record.key}: missing end')


def resume_edges(record, rom, pc):
    # Independently consume the next instruction from the returned physical PC.
    if pc != record.end or pc >= len(rom):
        raise ValueError(f'{record.key}: bad resume PC')
    if rom[pc] == 0x56 and pc+3 <= len(rom):
        delta = int.from_bytes(rom[pc+1:pc+3], 'little')
        edges = (('carry', (pc+1-BASE+delta) & 0xffff), ('no-carry', pc+3-BASE))
    elif rom[pc] == 0:
        edges = (('handler-6A18', -1),)
    else:
        raise ValueError(f'{record.key}: unverified successor')
    if edges != record.edges:
        raise ValueError(f'{record.key}: changed successor edges')
    return edges


def compile_program(config, rom, source, archive):
    macros, heroes = config['macros'], config['heroes']
    records = [parse(case, rom, macros) for case in config['records']]
    if not records or not heroes or any(not isinstance(h, str) or not h for h in heroes):
        raise ValueError('expected records and nonempty hero names')
    expected = {}
    runs = []
    for r in records:
        expected[r.key] = [layout(r, hero, macros) for hero in heroes]
        runs.append({'id':r.key, 'text':''.join(text for events in expected[r.key]
                                               for _, text in events)})
    index, blob = compile_runs(runs, source, archive)
    if blob is None:
        raise ValueError(f"missing glyphs: {index['missing']}")
    if len(index['glyphs']) > 62:
        raise ValueError(f"{[r.key for r in records]}: probe alphabet exceeds 62")
    alphabet = dict(enumerate(index['glyphs'], 1))
    codes = {c:b for b,c in alphabet.items()}
    streams = {r.key:encode_record(r, codes) for r in records}
    image = relocate(records, streams)
    entries = read_directory(image, records)
    results = []
    for r in records:
        def counted(text):
            return bytes([len(text), *(codes[c] for c in text)])
        bodies = {v:counted(macros[str(v)]) for k,v in r.tokens if k == 'macro'}
        variants = []
        for hero, reference in zip(heroes, expected[r.key]):
            name = counted(hero) if HERO in r.tokens else b''
            events, pc = execute(r, image, entries, alphabet, name, bodies)
            edges = resume_edges(r, rom, pc)
            if events != reference:
                raise ValueError(f'{r.key}: changed presentation or return')
            variants.append([len(text) for _, text in events])
        results.append(dict(id=r.key, original=r.end-r.start, compiled=len(streams[r.key]),
                            controls=[a for a,_ in reference], widths=variants,
                            resume=pc, opcode=rom[pc], edges=edges))
    return dict(records=results, image_sha256=digest(image), font_sha256=index['sha256'],
                alphabet=index['glyphs']), image


def inputs():
    return (json.loads((ROOT/'tests/dialogue-program.json').read_bytes()), original(),
            json.loads((ROOT/'data/dialogue-study.json').read_bytes()),
            (ROOT/'local/m04/fusion12.zip').read_bytes())


if __name__ == '__main__':
    report, _ = compile_program(*inputs())
    print(json.dumps(report, ensure_ascii=False, indent=2))
