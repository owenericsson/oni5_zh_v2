"""Offline evidence for event streams outside the static map graph."""
from collections import defaultdict
from dataclasses import dataclass
import json
import struct

from .event_codec import decode, encode
from .inline_dialogue import OP, source_span
from .map_events import ROOT, digest


@dataclass(frozen=True)
class Observation:
    frame: int
    reads: tuple
    resume: int


def observe(trace):
    """Keep the dispatch fetch, same-bank stream and first ROM fetch after end."""
    hits = defaultdict(list)
    last = active = pending = None
    for frame, bank, pc, _, af, _, _, hl, _ in struct.iter_unpack('<9H', trace):
        if pc == 0x2030:
            last = None
            if not 0x4000 <= hl < 0x8000:
                active = pending = None
                continue
            addr = ((bank & 31) - 1) * 0x4000 + hl
            last = (frame, addr)
            if pending:
                when, reads = pending
                hits[reads[0]].append(Observation(when, tuple(reads), addr))
                pending = None
            if active and addr >> 14 == active[1][0] >> 14:
                active[1].append(addr)
        elif pc == 0x6e88:
            active = (last[0], [last[1]]) if last else None
        elif pc == 0x1751 and af >> 8 == 0x7f and active:
            pending, active = active, None
    return hits


def resolve(case, rom, observations):
    """Return (offset, resume, tokens); never fall back from a failed map root."""
    key = case['id']
    if 'map' in case or 'event' in case:
        if not {'map', 'event'} <= case.keys():
            raise ValueError(f'{key}: incomplete map root')
        start, end, raw, _ = source_span(case, rom)
    else:
        rows = iter(map(json.loads, (ROOT/'data/event-crosscheck.jsonl').read_bytes().splitlines()))
        if digest(rom) != next(rows)['rom']:
            raise ValueError(f'{key}: original mismatch')
        candidates = [r for r in rows if r.get('kind') == 'event-only' and r.get('op') == '57'
                      and case['source'] == f"EV-57-ROM{r['offset']:05X}"]
        spans = set()
        for model in ('dmg', 'sgb'):
            matches = [r for r in candidates if r['id'].startswith(model+'-new-E')]
            if len(matches) != 1:
                raise ValueError(f'{key}: missing or ambiguous {model} origin')
            r = matches[0]
            start = r['offset']
            end = start + r['length']
            spans.add((start, end, r['stage']))
            evidence = observations.get(model, {}).get(start, [])
            if evidence != [Observation(r['frame'], tuple(range(start, end)), end)]:
                raise ValueError(f'{key}: {model} stream or resume mismatch')
        if (len(spans) != 1 or not 0 <= start < end < len(rom)
                or end != case['next'] or rom[end] != case['next_opcode']):
            raise ValueError(f'{key}: inconsistent span or successor')
        raw = rom[start:end]
    if raw[0] != OP:
        raise ValueError(f'{key}: expected $57')
    stream = decode(raw[1:], OP, start+1, key)
    if encode(stream, OP) != raw[1:]:
        raise ValueError(f'{key}: stream roundtrip failed')
    return start, end, stream
