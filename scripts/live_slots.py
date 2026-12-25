"""Join map provenance and timed writes; measure references, not transfer safety."""
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import struct
import sys

from .group_preload import SAMPLE, compile_ticks, key
from .handoff import START, FIRST, END, ROOT, POOL


@dataclass
class Span:
    group: str
    first: int
    stop: int
    slots: set[int]
    remaining: int
    cleared: int | None
    successor: int | None = None
    owned_cells: frozenset[int] = frozenset()


def provenance(folder, plans):
    """Index original columns and scroll copies by exact event return clock."""
    log = struct.iter_unpack('<5I', (folder/'map-log.bin').read_bytes())
    row = next(log, None)
    result = {}
    entry = source = None
    for i, s in enumerate(SAMPLE.iter_unpack((folder/'slot-samples.bin').read_bytes())):
        if s[1] == 0x6e88:
            if entry is not None:
                raise ValueError('nested event')
            entry = s[4:6]
            writes = []
        column = []
        while row and row[0] == i:
            _, pc, j, value, drawing = row
            row = next(log, None)
            if entry is None:
                raise ValueError('write outside event')
            if source is not None:
                if (pc, drawing, j+64, value) != (0x19fe, 0, *source):
                    raise ValueError('scroll mismatch')
                writes.append((pc, j, value, source[0]))
                source = None
            elif pc == 0x1851:
                source = j, value
            else:
                direct = drawing and pc == 0x19fe
                if direct:
                    column.append(j)
                writes.append((pc, j, value, -1 if direct else None))
        if column or s[1] == 0x1774:
            if s[1] != 0x1774 or len(column) != 2 or column[1] != column[0]+32:
                raise ValueError('bad column')
        if s[1] == 0x6e8b:
            at = s[0]*70224+s[2]
            if entry is None or source is not None or at in result:
                raise ValueError('bad event return')
            result[at] = entry, writes, s[7]
            entry = None
    # Auto ends inside a non-target event. Target returns are mandatory.
    if row or entry in plans:
        raise ValueError(('incomplete map log', folder.name, entry, row))
    return result


def events(folder):
    rows = []
    with (folder/'handoff.bin').open('rb') as f:
        while raw := f.read(20):
            frame, dot, pc, j, value = struct.unpack('<5I', raw)
            at = frame*70224+dot
            if rows and at < rows[-1][0]:
                raise ValueError('clock reversal')
            if pc == START:
                j = f.read(2048)
                if len(j) != 2048:
                    raise ValueError('short snapshot')
            rows.append((at, pc, j, value))
            if pc == END:
                yield rows
                rows = []
    if rows:
        raise ValueError('missing return')


def replay(rows, writes, groups, expected_map):
    # The two probes start at different PCs. Align at return, never by tile ID.
    # Extra prefix writes are allowed only before the first original column.
    offset = len(writes)-sum(pc < START for _, pc, _, _ in rows)
    if any(src == -1 for _, _, _, src in writes[:max(offset, 0)]):
        raise ValueError('unobserved column')
    owned = set()
    spans = []
    name = first = None
    columns = halves = 0
    for at, pc, j, value in rows:
        if pc in (START, END):
            if name is not None:
                if first is None or halves != 2*columns or columns != expected:
                    raise ValueError('incomplete columns')
                spans.append(Span(name, first, at, free, len(owned), None if owned else cleared,
                                  owned_cells=frozenset(owned)))
            if pc == END:
                break
            if name is not None and bytes(cells) != j:
                raise ValueError('map drift')
            n = len(spans)
            if n >= len(groups) or groups[n][0] != value:
                raise ValueError('group mismatch')
            _, name, expected = groups[n]
            cells = bytearray(j)
            first = sprites = cleared = None
            columns = halves = 0
        elif name is None:
            raise ValueError('missing start')
        elif pc == START+1:
            mask = j | (value << 32)
            sprites = {s for s in POOL if mask >> (s-128) & 1}
            if first is not None:
                free -= sprites
        elif pc == FIRST:
            if halves != 2*columns or sprites is None:
                raise ValueError('missing column or OAM')
            if first is None:
                if owned:
                    raise ValueError(('old cells at first column', name, len(owned)))
                if spans:
                    spans[-1].successor = at
                first = at
                free = POOL-set(cells)-sprites
            columns += 1
        elif pc < START:
            src = None
            if offset >= 0:
                if offset >= len(writes) or writes[offset][:3] != (pc, j, value):
                    raise ValueError('write mismatch')
                src = writes[offset][3]
            elif first is not None:
                raise ValueError('unmatched live write')
            offset += 1
            had_text = bool(owned)
            if src == -1:
                if halves >= 2*columns:
                    raise ValueError('unexpected column write')
                halves += 1
                owned.add(j)
                cleared = None
            else:
                if src is not None and cells[src] != value:
                    raise ValueError('scroll source drift')
                if src in owned:
                    owned.add(j)
                else:
                    owned.discard(j)
                    if first is not None:
                        free.discard(value)
            cells[j] = value
            if had_text and not owned:
                if first is None:
                    spans[-1].cleared = at
                else:
                    cleared = at
        elif pc not in (START+2, START+3):
            raise ValueError('unknown marker')
    if len(spans) != len(groups) or offset != len(writes) or cells != expected_map:
        raise ValueError('incomplete event or return drift')
    return spans


def compile_plans():
    keys = json.loads((ROOT/'data/wait-keys.json').read_bytes())['keys']
    ids = {k['group']: i for i, k in enumerate(keys, 1)}
    plans = {}
    needs = {}
    for record, lines in compile_ticks(ROOT/'local/batch-ga3t0zq3', ROOT/'local/m04/fusion12.zip'):
        bank, lo, hi = key(record)
        counts = Counter()
        for group, _, ticks in lines:
            counts[group.key] += len(ticks)
            needs[group.key] = len(group.patterns)
        plans[bank, lo+256*hi] = [(ids[k], k, c) for k, c in counts.items()]
    return plans, needs


def route_spans(folder, other, plans=None):
    """Yield target events in route order; the last span ends at return."""
    if plans is None:
        plans, _ = compile_plans()
    if (folder/'window.bin').read_bytes() != (other/'window.bin').read_bytes():
        raise ValueError('different windows')
    index = provenance(other, plans)
    for rows in events(folder):
        entry, writes, final = index.pop(rows[-1][0])
        yield replay(rows, writes, plans[entry], final)
    if any(e in plans for e, _, _ in index.values()):
        raise ValueError('missing target event')


def run(root, maps, *, slots_only=False):
    plans, needs = compile_plans()
    common = {k: POOL.copy() for k in needs}
    observed = []
    for model in ('dmg', 'sgb'):
        covered = set()
        for route in ('east', 'west', 'auto'):
            folder = root/f'{route}-{model}'
            other = maps/folder.name
            seen = []
            for spans in route_spans(folder, other, plans):
                for span in spans:
                    common[span.group] &= span.slots
                    observed.append(span)
                    seen.append(span.group)
            if len(seen) != (25 if route == 'auto' else 42):
                raise ValueError(('route coverage', route, len(seen)))
            covered.update(seen)
        if covered != needs.keys():
            raise ValueError('model coverage')
    if len(observed) != 218 or len(needs) != 42:
        raise ValueError('coverage')
    if not slots_only:
        margins = {k: len(v)-needs[k] for k, v in common.items()}
        print('windows', len(observed), 'minimum spare', min(margins.values()),
              'shortages', {k: v for k, v in margins.items() if v < 0})
        print('residual cells at return', Counter(s.remaining for s in observed if s.successor is None))
        transitions = [s for s in observed if s.successor is not None]
        print('adjacent pages', len(transitions), 'still live at hit', sum(bool(s.remaining) for s in transitions),
              'earliest clear relative to hit', min(s.cleared-s.stop for s in transitions))
        for k in common:
            pages = [s for s in observed if s.group == k and s.successor is not None]
            if pages:
                print(k, len(pages), 'max cells at hit', max(s.remaining for s in pages),
                      'latest clear relative to hit', max(s.cleared-s.stop for s in pages),
                      'minimum lead to first', min(s.successor-s.cleared for s in pages))
    return common


if __name__ == '__main__':
    run(Path(sys.argv[1]), Path(sys.argv[2]))
