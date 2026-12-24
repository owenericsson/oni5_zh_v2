"""Read pinned BDF glyphs and render the 8px control sheet."""
import hashlib
import io
import json
import re
from zipfile import ZipFile
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT/'data/glyph-sample.json'


def extract(data, archive, wanted):
    if hashlib.sha256(archive).hexdigest() != data['sha256']:
        raise ValueError('font archive mismatch')
    with ZipFile(io.BytesIO(archive)) as z:
        for name in data['notices']:
            if not z.read(name).strip():
                raise ValueError('empty notice: '+name)
        text = z.read(data['member']).decode()
    size = data.get('size',8)
    descent = {8:1,12:2}[size]
    if f'FONTBOUNDINGBOX {size} {size} 0 -{descent}\n' not in text:
        raise ValueError('unexpected font metrics')
    glyphs = {}
    for block in text.split('\nSTARTCHAR ')[1:]:
        c = chr(int(re.search(r'\nENCODING (\d+)', block)[1]))
        if c not in wanted:
            continue
        if c in glyphs:
            raise ValueError(f'duplicate encoding U+{ord(c):04X}')
        w,h,x,y = map(int,re.search(r'\nBBX ([^\n]+)',block)[1].split())
        top = size-descent-y-h
        rows = bytes.fromhex(block.split('\nBITMAP\n')[1].split('\nENDCHAR')[0])
        stride = (w+7)//8
        if not (0 < w <= size-x <= size and 0 < h <= size-top <= size and len(rows)==h*stride):
            raise ValueError('outside cell: '+c)
        values = [0]*size
        for i in range(h):
            row = int.from_bytes(rows[i*stride:(i+1)*stride],'big') >> (stride*8-w)
            values[top+i] = row << (size-w-x)
        glyphs[c] = bytes(values) if size==8 else tuple(values)
    return glyphs


def load(data, archive):
    wanted = set(''.join(data['lines']))
    glyphs = extract(data, archive, wanted)
    if wanted-set(glyphs):
        raise ValueError('missing: '+''.join(sorted(wanted-set(glyphs))))
    return glyphs


def render(data, glyphs):
    for c, rows in glyphs.items():
        if len(c)!=1 or len(rows)!=8 or not any(rows):
            raise ValueError(f'invalid tile: {c}')
    if len(set(glyphs.values())) != len(glyphs):
        raise ValueError('indistinguishable tiles')
    if len(data['lines']) != 4 or any(not 0<len(s)<=8 for s in data['lines']):
        raise ValueError('invalid design sheet')
    pixels = [bytearray([255]*160) for _ in range(144)]
    for i, text in enumerate(data['lines']):
        for j, c in enumerate(text):
            if c not in glyphs:
                raise ValueError(f'line {i+1}: missing U+{ord(c):04X}')
            for y, row in enumerate(glyphs[c]):
                for x in range(8):
                    if row & (128>>x):
                        pixels[16+i*16+y][12+j*8+x] = 0
    for row in pixels[8:80]:
        row[80:156] = bytes(76)
        row[88:152] = bytes(255-v for v in row[12:76])
    for i,c in enumerate('琥金丸隐忍继承者战斗'):
        for y,row in enumerate(glyphs[c]):
            for x in range(8):
                pixels[96+y][4+16*i+x] = 0 if row & (128>>x) else 242
    for i,c in enumerate('「」，。、：！？…'):
        for y,row in enumerate(glyphs[c]):
            for x in range(8):
                pixels[120+y][4+16*i+x] = 0 if row & (128>>x) else 242
    return pixels


def png(pixels, scale):
    def chunk(tag, data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    raw = b''.join((b'\0'+bytes(v for v in row for _ in range(scale)))*scale for row in pixels)
    header = struct.pack('>IIBBBBB',len(pixels[0])*scale,len(pixels)*scale,8,0,0,0,0)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')


if __name__ == '__main__':
    data = json.loads(SAMPLE.read_bytes())
    pixels = render(data, load(data, (ROOT/'local/m04/fusion-2026.11.10.zip').read_bytes()))
    out = ROOT/'reports/v0.4.0'
    out.mkdir(parents=True,exist_ok=True)
    for scale in (1,8):
        (out/f'glyphs-{scale}x.png').write_bytes(png(pixels, scale))
