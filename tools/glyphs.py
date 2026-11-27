import sys, json
from PIL import Image, ImageDraw
rom = open(sys.argv[1], 'rb').read()
blocks = [int(x, 16) for x in sys.argv[2].split(',')]
outdir = sys.argv[3]

uniq = {}      # glyph bytes -> id
order = []
blockmap = {}  # block offset -> list of (tile index, glyph id)
for p in blocks:
    dest = rom[p] | rom[p+1] << 8
    ln = rom[p+2] | rom[p+3] << 8
    t0 = (dest - 0x8000) // 16
    lst = []
    for i in range(ln // 16):
        g = bytes(rom[p+4+i*16:p+4+i*16+16:2])  # low plane only
        if g not in uniq:
            uniq[g] = len(order); order.append(g)
        lst.append((t0 + i, uniq[g]))
    blockmap[f'{p:06X}'] = lst

json.dump({'glyphs': [g.hex() for g in order], 'blocks': blockmap}, open(f'{outdir}/glyphs.json', 'w'))
print('unique glyphs', len(order))

S = 4; cols = 16; cell = 8*S + 14
rows = (len(order) + cols - 1) // cols
img = Image.new('L', (cols*cell, rows*cell), 255)
d = ImageDraw.Draw(img)
for i, g in enumerate(order):
    x0, y0 = (i % cols)*cell, (i // cols)*cell
    d.text((x0+1, y0), f'{i}', fill=120)
    for y in range(8):
        for x in range(8):
            if g[y] >> (7-x) & 1:
                d.rectangle([x0+3+x*S, y0+11+y*S, x0+3+x*S+S-1, y0+11+y*S+S-1], fill=0)
# split into pages of 8 rows
per = 8
for pg in range((rows + per - 1)//per):
    img.crop((0, pg*per*cell, cols*cell, min(rows, (pg+1)*per)*cell)).save(f'{outdir}/glyphs_p{pg:02d}.png')
print('pages', (rows + per - 1)//per)
