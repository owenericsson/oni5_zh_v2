"""Check native glyph ticks before emitting cursor-indexed, paired-column schedules."""
import json
from pathlib import Path
import struct
import sys

from .dialogue_tiles import prepare, ROOT


def ticks(trace, records):
    by_start = {r.start:r for r in records}
    if len(by_start) != len(records):
        raise ValueError('ambiguous dispatch address')
    cursor = current = None
    for frame, bank, pc, _, af, _, de, hl, sp in struct.iter_unpack('<9H', trace):
        if pc == 0x2030:
            cursor = ((bank & 31)-1)*16384+hl if 0x4000 <= hl < 0x8000 else None
        elif pc == 0x6e88:
            if current:
                raise ValueError(f'{current.key}: interrupted event')
            current = by_start.get(cursor)
            if current:
                if sp != 0xdfff or bank != 0x21:
                    raise ValueError(f'{current.key}: unexpected caller')
                begin, lines, column, row, ci = frame, [], 0, 1, 0
        elif pc == 0x1751 and current:
            value = af >> 8
            if value >= 0x80:  # one recursive call per expanded glyph follows
                continue
            if value < 0x7b:
                if de != (row << 8) + column or column >= 18:
                    raise ValueError(f'{current.key}: unexpected native coordinate at {frame}')
                column += 1
                continue
            clause = current.clauses[ci]
            if (cursor != clause.cursor or sp != 0xdffb or bool(column) != bool(clause.text)
                    or value != {'line':125, 'clear-reset':124, 'wait-reset':126, 'end':127}[clause.action]):
                raise ValueError(f'{current.key}: control mismatch at {frame}')
            if column:
                lines.append((row, column))
            ci += 1
            row = min(5, row+2) if value == 125 else 1
            column = 0
            if value == 127:
                yield current, begin, tuple(lines)
                current = None
    if current:
        raise ValueError(f'{current.key}: truncated event')


def schedule(directory, records):
    lock = json.loads((ROOT/'data/ordinary-batch.json').read_bytes())['records']
    expected = {(r['record'], c['route'], m, c[m]) for r in lock
                for c in r['contexts'] for m in ('dmg','sgb')}
    found, observed = {}, set()
    for route, model in sorted({(r,m) for _,r,m,_ in expected}):
        trace = (directory/f'{route}-{model}/events.bin').read_bytes()
        for record, start, lines in ticks(trace, records):
            observed.add((record.key,route,model,start))
            if found.setdefault(record.key,lines) != lines:
                raise ValueError(f'{record.key}: variable tick sequence')
    if expected - observed:
        raise ValueError(f'missing observations: {sorted(expected-observed)[:2]}')
    return found


def paired(row, count):
    """One pair per reveal, at most three map columns. Never split a shared tile."""
    top, bottom = row
    pairs = (len(top)+2)//3
    if len(top) != len(bottom) or not 1 <= pairs <= count <= 18:
        raise ValueError('infeasible native cadence')
    result = [b'']*count
    for i in range(pairs):
        x = i*3
        result[i*count//pairs] = bytes(v for pair in zip(top[x:x+3],bottom[x:x+3]) for v in pair)
    return result


def compile_ticks(directory, archive):
    records, _, groups = prepare(directory, archive)
    timings = schedule(directory, records)
    pages = iter(groups)
    for r in records:
        slots = iter(timings[r.key])
        chunks = []
        for page in r.pages():
            group = next(pages)
            for text, row in zip(page,group.rows,strict=True):
                y,count = next(slots)
                chunks.append((group,y,paired(row,count)))
        if next(slots,None) is not None:
            raise ValueError(f'{r.key}: extra native line')
        yield r, chunks


if __name__ == '__main__':
    result = list(compile_ticks(*map(Path,sys.argv[1:])))
    lines = [line for _,chunk in result for _,_,line in chunk]
    print(len(result), 'events;', len(lines), 'lines;', sum(map(len,lines)), 'native ticks;',
          sum(bool(t) for line in lines for t in line), 'paired draws')
