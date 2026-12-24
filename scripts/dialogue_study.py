"""ADR-001 offline mockups. Original frame pixels never leave local/."""
import argparse
from .glyph_sample import ROOT, SAMPLE, load, png
import hashlib
import json
import zlib
from pathlib import Path

CONFIG = ROOT/'data/dialogue-study.json'
LOCAL = ROOT/'local/m04'


def frame(path, digest):
    # Only the pinned M02 cold_boot.png encoder (RGB, one unfiltered IDAT).
    data = zlib.decompress(path.read_bytes()[41:-16])
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError('expected DMG new/talk from M02')
    return [bytearray(data[i+1:i+481:3]) for i in range(0,len(data),481)]


def wrap(text, cols):
    lines = []
    while text:
        n = min(cols,len(text))
        while n and (text[n-1]=='「' or (n<len(text) and text[n] in '。，！？、」')):
            n -= 1
        if not n:
            raise ValueError('no legal break')
        lines.append(text[:n])
        text = text[n:]
    return lines


def draw(base, config, glyphs, layout, inset=0):
    size,dx,dy = layout
    x,y,w,h = config['area']
    name,text = config['lines']
    cols = 1+(w-2*inset-size)//dx
    lines = wrap(text,cols)
    if inset<0 or cols<1 or min(dx,dy)<size or 2*dy+size>h or len(lines)>2 or len(name)>cols:
        raise ValueError('cannot fit one page')
    image = [row[:] for row in base]
    for row in image[y:y+h]:
        row[x:x+w] = bytes([255])*w
    top = y+(h-size-2*dy)//2
    for i,line in enumerate([name]+lines):
        for j,c in enumerate(line):
            for r,bits in enumerate(glyphs[c]):
                for k in range(size):
                    if bits & (1 << (size-1-k)):
                        image[top+i*dy+r][x+inset+j*dx+k] = 0
    return image, cols, lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('talk',type=Path)
    cfg = json.loads(CONFIG.read_bytes())
    base = frame(parser.parse_args().talk,cfg['frame_scanlines_sha256'])
    small = json.loads(SAMPLE.read_bytes())
    small['lines'] = cfg['lines']
    fonts = {8:load(small,(LOCAL/'fusion-2026.11.10.zip').read_bytes()),
             12:load(cfg,(LOCAL/'fusion12.zip').read_bytes())}
    images = []
    for layout in cfg['layouts']:
        image,cols,lines = draw(base,cfg,fonts[layout[0]],layout)
        print(layout,cols,lines)
        images.append(image)
        (LOCAL/('mock-%d-%d-%d.png'%tuple(layout))).write_bytes(png(image,1))
    padded,_,_ = draw(base,cfg,fonts[12],(12,14,16),inset=3)
    (LOCAL/'inset.png').write_bytes(png(padded,4))
    (LOCAL/'inset-1x.png').write_bytes(png(padded,1))
    for name,indices,height,zoom in [('sizes',[0,1],144,3),('spacing',[1,2,3],64,5),('leading',[4,1,5],64,5)]:
        sheet = []
        for idx in indices:
            if sheet:
                sheet.extend([bytes([210])*160]*4)
            sheet.extend(images[idx][:height])
        (LOCAL/f'{name}.png').write_bytes(png(sheet,zoom))


if __name__=='__main__':
    main()
