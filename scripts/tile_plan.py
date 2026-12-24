"""Offline 12px row compositor and guarded, physical-address tile load plans."""
from dataclasses import dataclass, replace
import json

from .glyph_index import ROOT, compile_runs


def candidate_slots():
    fact = json.loads((ROOT/'data/tile-lifetime.json').read_bytes())
    lo, hi = (int(a, 16) for a in fact['pool'].split('-'))
    if fact['stride'] != 16 or lo % 16 or hi % 16 or not 0x8800 <= lo <= hi < 0x8b80:
        raise ValueError('unexpected candidate layout')
    return range(lo, hi+1, 16)


def compose(glyphs, *, top=2):
    """Packed MSB-first 12x12 glyphs -> two tile rows, GB color 3 on 0."""
    glyphs = tuple(glyphs)
    if type(top) is not int or not 0 <= top <= 4 or not 1 <= len(glyphs) <= 12:
        raise ValueError('expected 1..12 glyphs, top 0..4')
    width = (12*len(glyphs)+7)//8
    rows = [0]*16
    for glyph in glyphs:
        if not isinstance(glyph, bytes) or len(glyph) != 18:
            raise ValueError('expected packed 18-byte glyph')
        bits = int.from_bytes(glyph, 'big')
        for y in range(12):
            rows[top+y] = rows[top+y] << 12 | ((bits >> (12*(11-y))) & 0xfff)
    pad = width*8 - 12*len(glyphs)
    raster = [(row << pad).to_bytes(width, 'big') for row in rows]
    return tuple(bytes(row[x] for row in raster[y:y+8] for _ in range(2))
                 for y in (0, 8) for x in range(width))


@dataclass(frozen=True)
class Stage:
    id: str
    tiles: tuple[bytes, ...]
    start: int
    end: int
    load: int


@dataclass(frozen=True)
class Step:
    id: str
    refs: tuple[int, ...]
    loads: tuple[tuple[int, bytes], ...]
    load: int
    restore: tuple[int, ...] = ()
    restore_after: int | None = None
    owner: str = 'original-base-kana'
    source: str = 'verified-entry-snapshot'

    @property
    def write_bytes(self):
        return 16*len(self.loads)

    @property
    def restore_bytes(self):
        return 16*len(self.restore)


class Shortage(ValueError):
    def __init__(self, key, need, available, live, blocked):
        self.gap = need - available
        self.blocked = tuple(sorted(blocked))
        super().__init__(f'{key}: need={need} available={available} gap={self.gap} '
                         f'live={live} blocked={len(blocked)}')


def plan(stages, slots, *, writes=()):
    """Slots must be externally authorized for the whole lease, including restore.

    writes: all original (frame, VRAM byte address) stores over that lease.
    Any touched pattern is excluded, even if the write falls between stages.
    """
    stages, slots = tuple(stages), tuple(slots)
    if not stages:
        raise ValueError('empty group')
    candidates = candidate_slots()
    if any(type(a) is not int or a not in candidates for a in slots):
        raise ValueError('unknown or reserved physical slot')
    if len(slots) != len(set(slots)):
        raise ValueError('duplicate slot')
    seen, patterns, previous = set(), {}, -1
    for s in stages:
        if not isinstance(s.id, str) or not s.id.strip() or s.id in seen:
            raise ValueError(f'invalid or duplicate stage: {s.id}')
        if (not all(type(f) is int for f in (s.load, s.start, s.end)) or
                not max(previous, 0) <= s.load < s.start <= s.end):
            raise ValueError(f'{s.id}: invalid load or lifetime')
        if not isinstance(s.tiles, (tuple, list)) or not s.tiles or any(
                not isinstance(t, bytes) or len(t) != 16 for t in s.tiles):
            raise ValueError(f'{s.id}: expected nonempty 2bpp tiles')
        patterns.update(dict.fromkeys(s.tiles))
        previous = s.load
        seen.add(s.id)
    blocked = set()
    for frame, address in writes:
        if (type(frame) is not int or frame < 0 or type(address) is not int
                or not 0x8000 <= address < 0xa000):
            raise ValueError('invalid original VRAM store')
        blocked.add(address & ~15)
    blocked.intersection_update(slots)
    pool = sorted(set(slots) - blocked)
    preload = len(patterns) <= len(pool)
    resident, through, steps = {}, {}, []
    for s in stages:
        # A prefetched pattern is already pinned, even before first display.
        wanted = patterns if preload else dict.fromkeys(s.tiles)
        pinned = {t for t, end in through.items() if end >= s.load}
        need = len(pinned.union(wanted))
        if need > len(pool):
            raise Shortage(s.id, need, len(pool), len(pinned), blocked)
        loads = []
        # Use untouched slots before evicting a reusable, expired pattern.
        occupants = {a:t for t,a in resident.items()}
        free = [a for a in pool if a not in occupants]
        free.extend(a for a in pool if a in occupants and occupants[a] not in wanted
                    and occupants[a] not in pinned)
        available = iter(free)
        for tile in wanted:
            if tile not in resident:
                a = next(available)
                if a in occupants:
                    del resident[occupants[a]]
                resident[tile] = a
                loads.append((a, tile))
        for tile in s.tiles:
            through[tile] = max(through.get(tile, -1), s.end)
        steps.append(Step(s.id, tuple(resident[t] for t in s.tiles), tuple(loads), s.load))
    steps[-1] = replace(steps[-1], restore=tuple(sorted(resident.values())),
                        restore_after=max(s.end for s in stages))
    return tuple(steps)


def study():
    """Measure real, checked font bitmaps; no game image or disk output."""
    cases = json.loads((ROOT/'tests/tile-plan.json').read_bytes())
    source = json.loads((ROOT/'data/dialogue-study.json').read_bytes())
    runs = [{'id':key, 'text':''.join(lines)} for key,lines in cases.items()]
    index, blob = compile_runs(runs, source, (ROOT/'local/m04/fusion12.zip').read_bytes())
    if blob is None:
        raise ValueError(index['missing'])
    font = {c:blob[18*i:18*i+18] for i,c in enumerate(index['glyphs'])}
    result = {}
    for key, lines in cases.items():
        tiles = tuple(t for line in lines for t in compose(font[c] for c in line))
        counts = dict(cells=sum(map(len, lines)), glyphs=len(set(''.join(lines))),
                      positions=len(tiles), unique=len(set(tiles)))
        try:
            step, = plan([Stage(key, tiles, 1, 1, 0)], candidate_slots())
        except Shortage as exc:
            counts.update(gap=exc.gap)
        else:
            counts.update(gap=0, load_bytes=step.write_bytes)
        result[key] = counts
    return result


if __name__ == '__main__':
    print(json.dumps(study(), indent=2))
