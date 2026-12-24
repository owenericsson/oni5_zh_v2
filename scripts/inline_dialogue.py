"""Offline compiler probe for exact-fit $57 text with one native line break."""
import json

from .event_codec import END, decode
from .glyph_index import compile_runs
from .map_events import BASE, ROOT, digest, directory, original, walk

OP = 0x57
LINE = ('control', 'line')


def assemble(key, raw, offset, lines, index):
    if not raw or raw[0] != OP:
        raise ValueError(f'{key}: expected $57')
    tokens = decode(raw[1:], OP, offset+1, key)
    controls = [(i, token) for i, token in enumerate(tokens) if token[0] != 'glyph']
    if [token for _, token in controls] != [LINE, END]:
        raise ValueError(f'{key}: unsupported controls/name/macro {controls}')
    if len(lines) != 2 or any(not 1 <= len(s) <= 12 for s in lines):
        raise ValueError(f'{key}: expected two lines of 1..12 cells')
    if [len(s) for s in lines] != [controls[0][0], len(tokens)-2-controls[0][0]]:
        raise ValueError(f'{key}: not an exact fit; padding and early end forbidden')
    # Probe-local codes are not global glyph IDs or Tile slots.
    ids = {c:i for i,c in enumerate(index['glyphs'])}
    chars = sorted(set(''.join(lines)))
    missing = set(chars)-ids.keys()
    if missing:
        raise ValueError(f'{key}: missing {sorted(missing)}')
    mapping = {c:i for i,c in enumerate(chars, 1)}
    table = {code:ids[c] for c,code in mapping.items()}
    out = bytearray([OP])
    for line, (position, _) in zip(lines, controls):
        out.extend(mapping[c] for c in line)
        out.append(raw[position+1])
    return bytes(out), table


def verify(key, before, after, start, successor, lines, table, glyphs):
    if (len(before) != len(after) or before[:start+1] != after[:start+1]
            or before[successor:] != after[successor:]):
        raise ValueError(f'{key}: changed outside payload')
    pos = start+1
    decoded = ['']
    while pos < successor:
        code = after[pos]
        pos += 1
        if code in (0x7d, 0x7f):
            if before[pos-1] != code:
                raise ValueError(f'{key}: moved control at {pos-1:X}')
            if code == 0x7f:
                if pos != successor or decoded != lines:
                    raise ValueError(f'{key}: incorrect text or successor')
                return pos
            decoded.append('')
        elif 1 <= code <= 24 and code in table:
            decoded[-1] += glyphs[table[code]]
        else:
            raise ValueError(f'{key}: unknown code at {pos-1:X}')
    raise ValueError(f'{key}: missing end')


def trace(case, image):
    data = image[BASE:]
    return walk(data, directory(data), case['map'], case['event'])


def source_span(case, rom):
    key = case['id']
    if digest(rom) != json.loads((ROOT/'data/original.json').read_bytes())['sha256']:
        raise ValueError(f'{key}: original mismatch')
    manifest = (ROOT/'data/event-roundtrip.jsonl').read_bytes().splitlines()[1:]
    hits = [row for row in map(json.loads, manifest) if row[0] == case['source']]
    if len(hits) != 1:
        raise ValueError(f'{key}: missing or ambiguous source')
    _, start, size, fingerprint, roots = hits[0]
    end = start+size
    raw = rom[start:end]
    if digest(raw) != fingerprint or end != case['next'] or rom[end] != case['next_opcode']:
        raise ValueError(f'{key}: span or successor mismatch')

    original_path = trace(case, rom)
    if (roots != [original_path['id']] or original_path['gaps']
            or (start-BASE, end-1-BASE) not in original_path['text']
            or not any(pc == end-BASE for pc, _, _ in original_path['edges'])):
        raise ValueError(f'{key}: unresolved or shared source')
    return start, end, raw, original_path


def probe(case, rom, index):
    key, lines = case['id'], case['lines']
    start, end, raw, original_path = source_span(case, rom)
    payload, table = assemble(key, raw, start, lines, index)
    patched = rom[:start]+payload+rom[end:]
    pos = verify(key, rom, patched, start, end, lines, table, index['glyphs'])
    if trace(case, patched) != original_path:
        raise ValueError(f'{key}: event graph changed')
    return dict(id=key, source=case['source'], root=original_path['id'], start=start, size=len(raw),
                next=pos, next_opcode=patched[pos], edges=len(original_path['edges']),
                spans=len(original_path['text']), payload_sha256=digest(payload),
                font_sha256=index['sha256'], local_to_glyph=table)


def main():
    case = json.loads((ROOT/'tests/inline-dialogue.json').read_bytes())
    source = json.loads((ROOT/'data/dialogue-study.json').read_bytes())
    index, blob = compile_runs([{'id':case['id'], 'text':''.join(case['lines'])}], source,
                               (ROOT/'local/m04/fusion12.zip').read_bytes())
    if blob is None:
        raise ValueError(index['missing'])
    print(json.dumps(probe(case, original(), index), indent=2))


if __name__ == '__main__':
    main()
