"""Validate catalog v1 without reading ROM bytes or inferring reachability."""
import json
import re

from .build_rom import ROOT
from .rom_address import BANK_SIZE, to_offset


def require(ok, path, message):
    if not ok:
        raise ValueError(f'{path}: {message}')


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, key, 'duplicate JSON key')
        obj[key] = value
    return obj


def fields(obj, names, path):
    require(isinstance(obj, dict), path, 'expected object')
    expected = set(names.split())
    require(not expected - obj.keys(), path, f'missing {sorted(expected - obj.keys())}')
    require(not obj.keys() - expected, path, f'unknown {sorted(obj.keys() - expected)}')


def text(value):
    return isinstance(value, str) and bool(value.strip())


def strings(items, path):
    require(isinstance(items, list) and all(map(text, items)), path, 'expected list of strings')


def location(obj, path):
    fields(obj, 'offset bank cpu length', path)
    require(all(type(n) is int for n in obj.values()), path, 'integer address required')
    try:
        offset = to_offset(obj['bank'], obj['cpu'])
    except ValueError as exc:
        raise ValueError(f'{path}: {exc}') from exc
    require(offset == obj['offset'], path, 'offset disagrees with bank:cpu')
    require(0 < obj['length'] <= BANK_SIZE - offset % BANK_SIZE, path, 'invalid or cross-bank span')


def index(doc, name, prefix, keys):
    rows = doc[name]
    require(isinstance(rows, list), name, 'expected list')
    result = {}
    for i, row in enumerate(rows):
        path = f'{name}[{i}]'
        if isinstance(row, dict) and text(row.get('id')):
            path += ':' + row['id']
        fields(row, 'id ' + keys, path)
        key = row['id']
        require(text(key) and re.fullmatch(prefix + r'[0-9]{6}', key), path, 'invalid ID')
        require(key not in result, path, 'duplicate ID')
        result[key] = row
    return result


def validate(doc, scope, sha256):
    fields(doc, 'version scope rom_sha256 terms macros records triggers', 'catalog')
    require(type(doc['version']) is int and doc['version'] == 1, 'catalog', 'unsupported version')
    require(doc['scope'] == scope and doc['rom_sha256'] == sha256, 'catalog', 'scope or ROM mismatch')
    terms = index(doc, 'terms', 'T', 'meaning zh')
    macros = index(doc, 'macros', 'M', 'meaning parameters')
    records = index(doc, 'records', 'R', 'source location terms macros controls zh review')
    triggers = index(doc, 'triggers', 'E', 'record region kind entry condition speaker compiled verification evidence')
    for key, term in terms.items():
        require(text(term['meaning']) and text(term['zh']), key, 'invalid term')
    for key, macro in macros.items():
        params = macro['parameters']
        strings(params, key)
        require(text(macro['meaning']) and len(set(params)) == len(params), key, 'invalid macro definition')
    for key, row in records.items():
        location(row['location'], key + '.location')
        require(row['source'] in ('inline', 'pointer', 'table', 'graphic'), key, 'invalid source')
        strings(row['controls'], key + '.controls')
        strings(row['terms'], key + '.terms')
        for term in row['terms']:
            require(term in terms, key, f'unknown term {term}')
        require(isinstance(row['macros'], list), key, 'expected macro calls')
        for call in row['macros']:
            fields(call, 'id args', key + '.macros')
            ref = call['id']
            require(text(ref) and ref in macros, key, f'unknown macro {ref}')
            strings(call['args'], key + '.args')
            require(len(call['args']) == len(macros[ref]['parameters']), key, f'{ref} argument count')
        status = row['review']
        require(status in ('pending', 'draft', 'approved'), key, 'invalid review')
        require(row['zh'] is None if status == 'pending' else text(row['zh']), key, 'translation/review mismatch')
    for key, row in triggers.items():
        location(row['entry'], key + '.entry')
        ref = row['record']
        require(text(ref) and ref in records, key, f'unknown record {ref}')
        for name in ('region', 'kind', 'condition', 'speaker'):
            require(text(row[name]), key, f'empty {name}')
        require(type(row['compiled']) is bool, key, 'compiled must be boolean')
        state = row['verification']
        require(state in ('pending', 'synthetic', 'natural', 'failed'), key, 'invalid verification')
        require(row['evidence'] is None if state == 'pending' else text(row['evidence']), key, 'invalid evidence')
        if state in ('natural', 'synthetic'):
            require(row['compiled'] and records[ref]['review'] == 'approved', key, 'unapproved or uncompiled')
    return len(records), len(triggers)


def check_catalog(fixture):
    path = ROOT / ('tests/catalog.json' if fixture else 'data/catalog.json')
    scope = 'synthetic' if fixture else 'original'
    sha = json.loads((ROOT/'data/original.json').read_text())['sha256']
    doc = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    records, triggers = validate(doc, scope, sha)
    print(f'PASS {scope}: {records} records, {triggers} triggers; structure only, no coverage claim')
