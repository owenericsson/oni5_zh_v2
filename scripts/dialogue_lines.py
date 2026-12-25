"""Validate translated clauses against native control boundaries, not a screen size."""
from dataclasses import dataclass
import re

from .dialogue_origin import resolve
from .map_events import digest


@dataclass(frozen=True)
class Clause:
    text: str
    action: str
    cursor: int
    references: tuple


@dataclass(frozen=True)
class Dialogue:
    key: str
    start: int
    resume: int
    clauses: tuple

    def pages(self):
        """Logical groups only. No hidden waits or assumption that every line fits."""
        group = []
        for clause in self.clauses:
            if clause.text:
                group.append(clause.text)
            if clause.action in ('wait-reset', 'clear-reset', 'end') and group:
                yield tuple(group)
                group = []


def compile_dialogue(case, rom, observations, hero):
    key = case['id']
    start, resume, tokens = resolve(case, rom, observations)
    if digest(rom[start:resume]) != case['sha256']:
        raise ValueError(f'{key}: source changed')
    segments = case['segments']
    clauses, refs = [], []
    first = start+1
    for cursor, (kind, value) in enumerate(tokens, first):
        if kind != 'control':
            if kind != 'glyph':
                refs.append((kind, value))
            continue
        index = len(clauses)
        label = f'{key} clause {index}'
        if index >= len(segments):
            raise ValueError(f'{label}: missing clause')
        text, expected, action = segments[index]
        if action != value or expected != [{k:v} for k,v in refs]:
            raise ValueError(f'{label}: changed reference or control')
        if not isinstance(text, str) or bool(text) != (first < cursor):
            raise ValueError(f'{label}: text crossed control boundary')
        if (text.count('{hero}') != refs.count(('name', 'hero'))
                or re.search(r'[{}\s]', text.replace('{hero}', ''))):
            raise ValueError(f'{label}: invalid placeholder or whitespace')
        if '{hero}' in text and not hero:
            raise ValueError(f'{label}: empty hero')
        rendered = text.replace('{hero}', hero)
        if len(rendered) > 12:
            raise ValueError(f'{label}: width {len(rendered)} > 12')
        clauses.append(Clause(rendered, action, cursor, tuple(refs)))
        first, refs = cursor+1, []
    if len(clauses) != len(segments) or clauses[-1].action != 'end' or first != resume:
        raise ValueError(f'{key}: invalid termination')
    return Dialogue(key, start, resume, tuple(clauses))
