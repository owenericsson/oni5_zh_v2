"""Frozen discovery snapshot, not a counter of translated strings."""
from collections import Counter, defaultdict
import json

from .crosscheck import OUT, ROOT, digest

DEST = ROOT/'reports/coverage/v0.3.0'
STAGES = {
    'naming': ('name story', 'M07-02'), 'battle': ('fight reward', 'M09-01'),
    'status': ('menu1 solo menu2 pair return1 return2', 'M07-04'),
    'shop': ('stock choose sell1 sell2 sell3 buy outside', 'M08-03'),
    'inn': ('price rest', 'M08-02'), 'start': ('start done', 'M07-03'),
    'system': ('save slot', 'M07-05'),
}


def windows_context(x, entries):
    stage = x['stage']
    if x['anchors']:
        module, = x['anchors']
        if stage == 'sell1':
            return 'shop', 'M08-04'
        return module, entries[module]['owner']
    for module, (stages, owner) in STAGES.items():
        if stage in stages.split():
            return module, owner
    raise ValueError('unassigned window stage: '+stage)


def build(rows, entries, empty):
    result = {}
    linked = Counter()

    def add(key, record, region, module, branch, owner, reason, refs=(), confirmed=False):
        if key in result:
            raise ValueError('duplicate ID: '+key)
        result[key] = dict(id=key, record=record, region=region, module=module, branch=branch,
                           owner=owner, reason=reason, refs=list(refs), status='required' if confirmed else 'unknown')
        linked.update(refs)

    # Pair observations by frozen replay position, but never use a frame as a confirmed ID.
    groups = defaultdict(list)
    for key, x in rows.items():
        kind = x['kind']
        if key.startswith('sgb-'):
            continue
        if key.startswith('dmg-'):
            peer = rows['sgb-'+key[4:]]
            if any(x.get(k) != peer.get(k) for k in ('kind','offset','length','op','source','ret','anchors','ref')):
                raise ValueError('model mismatch: '+key)
            branch = x['stage']
            if branch != peer['stage'] and (branch, peer['stage'], kind) != ('fight','reward','buffer'):
                raise ValueError('stage mismatch: '+key)
            if 'op' in x:
                bank = x['offset']//16384
                region, module, owner = {4: ('opening','story','M06-02'), 8: ('party','select','M06-04'),
                    12: ('M03','npc' if branch in ('talk','again') else 'story',
                         'M06-04' if branch in ('talk','again') else 'M06-02')}[bank]
                record = x['ref'] or f"EV-{x['op']}-ROM{x['offset']:05X}"
            else:
                module, owner = windows_context(x, entries)
                region = {'naming':'opening', 'battle':'opening', 'shop':'route-shop',
                          'item':'route-shop', 'inn':'route-inn'}.get(module, 'interface')
                if kind == 'buffer' or not x['anchors']:
                    reason = '追写入者、身份及是否需译' if kind == 'buffer' else '核实分支、刷新及源用途'
                    add('Q-'+key[4:], x['source'], region, module, branch+':'+x['ret'], owner,
                        reason, [key, peer['id']])
                    continue
                record = 'LIST-'+x['source'].replace(':','-')
                branch += '-'+x['ret']
            groups[record,region,module,branch,owner].extend([key,peer['id']])
        elif 'roots' in x:
            for root in x['roots']:
                if x['hits']:
                    if len(x['roots']) != 1:
                        raise ValueError('ambiguous observed root: '+key)
                    continue
                add(f'Q-{root}-{key}', key, root[:3], 'map', root, 'M06-01', '未实测，核实条件及可达性', [key])
        else:
            region = key[2:5] if kind=='pending' else key[:3] if kind=='no-text-root' else 'unmapped'
            add(key, key, region, kind, key, 'M06-01', {'pending':'追解释器停址', 'candidate':'区分参数与正文',
                'no-text-root':'核实无正文根及间接调用'}[kind], [key])
    for (record,region,module,branch,owner), refs in groups.items():
        add(f'C-{record}-{branch}', record, region, module, branch, owner, '待译审、编译和中文自然回放', refs, True)
    for name, item in entries.items():
        add('Q-WIN-'+name, 'WIN-'+name, 'cross-region', name, 'remaining', item['owner'], item['gap'])
    for slot in empty:
        key = f'M{slot:02X}'
        add('Q-EMPTY-'+key, key, key, 'empty-slot', 'directory', 'M06-01', '零槽位，复核地图目录范围')
    for key, x in rows.items():
        expected = len(x['roots']) if 'roots' in x else 1
        if x['kind']=='observed':
            if not x['hits'] or any(rows[k]['ref'] != key or linked[k]!=1 for k in x['hits']):
                raise ValueError('broken hits: '+key)
            continue
        if linked[key] != expected:
            raise ValueError('unaccounted evidence: '+key)
    return [result[k] for k in sorted(result)]


def snapshot():
    header, *data = map(json.loads, OUT.read_bytes().splitlines())
    rows = {x['id']:x for x in data}
    if len(rows)!=len(data):
        raise ValueError('duplicate evidence')
    paths = [OUT, ROOT/'data/windows.json', ROOT/'data/map-events/index.json', ROOT/header['title'],
             ROOT/'data/event-roundtrip.jsonl', ROOT/'data/catalog.json']
    windows, index = [json.loads(p.read_bytes()) for p in paths[1:3]]
    if (digest(paths[1].read_bytes()) != header['windows'] or digest(paths[4].read_bytes()) != header['static']
            or header['rom'] != index['rom_sha256'] or header['rom'] != windows['rom']):
        raise ValueError('inconsistent discovery inputs')
    catalog = json.loads(paths[-1].read_bytes())
    if catalog['triggers'] or catalog['records']:
        raise ValueError('new catalog requires a versioned coverage reconciliation')
    items = build(rows, windows['entries'], index['empty_slots'])
    for x in items:
        if x['id']=='Q-WIN-title':
            x['refs'].append(header['title'])
    missing = sorted(set(rows) - {k for item in items for k in item['refs']} - {i['record'] for i in items})
    if missing:
        raise ValueError('missing coverage: '+missing[0])
    owners = (ROOT/'TASKS.md').read_text()
    totals = defaultdict(Counter)
    for item in items:
        if '**'+item['owner']+' 验收条件**' not in owners or not item['reason']:
            raise ValueError('unassigned: '+item['id'])
        totals[item['region'],item['module']][item['status']] += 1
    required = [x for x in items if x['status']=='required']
    meta = dict(version='v0.3.0', last_verified_build='original:'+header['rom'],
                inputs={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in paths},
                N=len(required), unknown=len(items)-len(required), exceptions=[], fallbacks=None,
                reviewed=0, compiled=0, natural_zh=0, missing=missing,
                batches=[dict(region=r,module=m,N=c['required'],unknown=c['unknown'])
                         for (r,m), c in sorted(totals.items())])
    return {'summary.json':(json.dumps(meta, indent=2)+'\n').encode(),
            'contexts.jsonl':''.join(json.dumps(x, ensure_ascii=False, separators=(',',':'))+'\n' for x in items).encode()}


def check(create=False):
    files = snapshot()
    if create:
        DEST.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        path = DEST/name
        if create:
            with path.open('xb') as f:
                f.write(content)
        if path.read_bytes() != content:
            raise ValueError('coverage snapshot changed: '+name)
    meta = json.loads(files['summary.json'])
    print('PASS', {k:meta[k] for k in ('N','unknown','exceptions','missing')})
