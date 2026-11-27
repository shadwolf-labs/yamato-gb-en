"""Render bank-15 table entries (font chunk, grid) as images + text."""
import sys, json
from PIL import Image, ImageDraw
sys.path.insert(0, '/home/claude/tools')
from charmap import G
rom = open(sys.argv[1], 'rb').read()
gj = json.load(open('/home/claude/out/g/glyphs.json'))
BANK = 15 * 0x4000
def r16(a): return rom[BANK + a - 0x4000] | rom[BANK + a - 0x4000 + 1] << 8
ents = [(r16(0x4000 + 4*i), r16(0x4002 + 4*i)) for i in range(23)]
imgs = []
txt = []
for i, (f, s) in enumerate(ents):
    if f == 0: continue
    fo = BANK + f - 0x4000
    tm = {t: G[g] for t, g in gj['blocks'][f'{fo:06X}']}
    vram = {}
    dest = rom[fo] | rom[fo+1] << 8; ln = rom[fo+2] | rom[fo+3] << 8
    for k in range(ln // 16): vram[(dest-0x8000)//16 + k] = rom[fo+4+k*16:fo+20+k*16]
    so = BANK + s - 0x4000
    rows, cols = rom[so], rom[so+1]
    grid = rom[so+2:so+2+rows*cols]
    img = Image.new('L', (cols*8, rows*8), 255); px = img.load()
    lines = []
    for r in range(rows):
        ln_ = ''
        for c in range(cols):
            t = grid[r*cols + c]
            ln_ += tm.get(t, '　' if t == 0x7C else f'{{{t:02X}}}')
            g = vram.get(t)
            if g:
                for y in range(8):
                    for x in range(8):
                        if g[2*y] >> (7-x) & 1: px[c*8+x, r*8+y] = 0
        lines.append(ln_)
    txt.append(f'--- b15 entry {i} font ${f:04X} grid ${s:04X} ({rows}x{cols})\n' + '\n'.join(lines))
    imgs.append((i, img.resize((cols*24, rows*24), Image.NEAREST)))
print('\n'.join(txt))
W = max(im.width for _, im in imgs) + 40
H = sum(im.height + 8 for _, im in imgs)
sheet = Image.new('L', (W, H), 160); d = ImageDraw.Draw(sheet); y = 0
for i, im in imgs:
    d.text((2, y), str(i), fill=0); sheet.paste(im, (40, y)); y += im.height + 8
sheet.save(sys.argv[2])
