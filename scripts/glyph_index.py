"""Build a deterministic ROM-side 12px font subset from resolved text runs."""
import argparse
import hashlib
import json
from pathlib import Path

from .glyph_sample import ROOT, extract, png


def records(items):
    texts = {}
    if not isinstance(items, list) or not items:
        raise ValueError('expected a non-empty record list')
    for item in items:
        key, text = item['id'], item['text']
        if not isinstance(key, str) or not key.strip() or key in texts:
            raise ValueError(f'invalid or duplicate ID: {key!r}')
        if not isinstance(text, str) or not text:
            raise ValueError(f'{key}: expected non-empty text')
        texts[key] = text
    return dict(sorted(texts.items()))


def pack(rows):
    if len(rows) != 12 or not any(rows) or not all(0 <= r < 4096 for r in rows):
        raise ValueError('invalid 12px bitmap')
    return b''.join(((a << 12) | b).to_bytes(3, 'big')
                    for a, b in zip(rows[::2], rows[1::2]))


def compile_runs(items, source, archive):
    texts = records(items)
    if source['size'] != 12:
        raise ValueError('expected 12px font')
    wanted = set(''.join(texts.values()))
    glyphs = extract(source, archive, wanted)
    missing = [{'id': key, 'position': pos, 'codepoint': f'U+{ord(c):04X}'}
               for key, text in texts.items() for pos, c in enumerate(text, 1)
               if c not in glyphs or not any(glyphs[c])]
    report = {'font_sha256': source['sha256'], 'missing': missing}
    if missing:
        return report, None
    ids = {c: i for i, c in enumerate(sorted(wanted))}
    blob = b''.join(pack(glyphs[c]) for c in ids)
    report.update(format='12x12-1bpp-msb', bytes_per_glyph=18,
                  sha256=hashlib.sha256(blob).hexdigest(),
                  glyphs=list(ids), runs={k: [ids[c] for c in s] for k, s in texts.items()})
    return report, blob


def preview(blob):
    # Read packed bytes back, rather than drawing from the input BDF.
    count = len(blob)//18
    cols = min(8, count)
    pixels = [bytearray([255] * (cols*16)) for _ in range(16*((count+cols-1)//cols))]
    for i in range(count):
        bits = int.from_bytes(blob[i*18:(i+1)*18], 'big')
        for p in range(144):
            y, x = divmod(p, 12)
            pixels[16*(i//cols)+2+y][16*(i%cols)+2+x] = 0 if bits & (1 << (143-p)) else 240
    return png(pixels, 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output_name', help='new directory name under local/m04')
    args = parser.parse_args()
    if args.output_name != Path(args.output_name).name or args.output_name in ('', '..'):
        parser.error('expected a directory name')
    folder = ROOT/'local/m04'
    out = folder/args.output_name
    source = json.loads((ROOT/'data/dialogue-study.json').read_bytes())
    try:
        report, blob = compile_runs(json.loads(args.input.read_bytes()), source,
                                    (folder/'fusion12.zip').read_bytes())
        out.mkdir()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    encoded = json.dumps(report, ensure_ascii=False, indent=2)+'\n'
    if blob is None:
        (out/'missing.json').write_text(encoded, encoding='utf-8')
        parser.exit(1, encoded)
    (out/'font.bin').write_bytes(blob)
    (out/'preview.png').write_bytes(preview(blob))
    (out/'index.json').write_text(encoded, encoding='utf-8')
    print(f"{sum(map(len, report['runs'].values()))} references, {len(report['glyphs'])} glyphs, "
          f"{len(blob)} bytes, SHA-256 {report['sha256']}")


if __name__ == '__main__':
    main()
