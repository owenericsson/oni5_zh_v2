"""Pack a logical group, without assuming ownership or any transfer window."""
from dataclasses import dataclass
import json
from pathlib import Path
import sys

from .dialogue_lines import compile_dialogue
from .dialogue_origin import observe
from .tile_plan import candidate_slots, compose, compile_runs, ROOT


@dataclass(frozen=True)
class Group:
    key: str
    patterns: tuple
    rows: tuple


def pack(key, page, font):
    index = {}
    rows = []
    for line in page:
        missing = set(line) - font.keys()
        if missing:
            raise ValueError(f'{key}: missing glyphs {sorted(missing)}')
        tiles = compose(font[c] for c in line)
        refs = bytes(index.setdefault(tile, len(index)) for tile in tiles)
        if len(index) > len(candidate_slots()):
            raise ValueError(f'{key}: group requires {len(index)} patterns')
        half = len(refs)//2
        rows.append((refs[:half], refs[half:]))
    return Group(key, tuple(index), tuple(rows))


def prepare(directory, archive):
    observations = {m:observe((directory/f'east-{m}/events.bin').read_bytes())
                    for m in ('dmg', 'sgb')}
    rom = (ROOT/'roms/original/oni5_original.gb').read_bytes()
    hero, = [v['zh'] for v in json.loads((ROOT/'data/glossary.json').read_bytes())['terms']
             if v['id'] == 'person.hero']
    cases = json.loads((ROOT/'data/ordinary-lines.json').read_bytes())
    records = [compile_dialogue(r, rom, observations, hero) for r in cases]
    runs = [dict(id=r.key, text=''.join(c.text for c in r.clauses)) for r in records]
    study = json.loads((ROOT/'data/dialogue-study.json').read_bytes())
    idx, raw = compile_runs(runs, study, archive.read_bytes())
    font = {c:raw[i*18:i*18+18] for i,c in enumerate(idx['glyphs'])}
    groups = [pack(f'{r.key}:{i}', page, font) for r in records
              for i,page in enumerate(r.pages())]
    return records, font, groups


if __name__ == '__main__':
    records, font, groups = prepare(*map(Path, sys.argv[1:]))
    print(len(records), 'records;', len(font), 'glyphs;', len(groups), 'groups; peak',
          max((len(g.patterns), g.key) for g in groups), 'static only')
