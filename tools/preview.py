"""Render every re-encoded message from a built ROM, as it would look in the window (one image per page).
usage: preview.py <built.gb> <out.png>"""
import sys
from PIL import Image, ImageDraw
rom = open(sys.argv[1], 'rb').read()
MSG_BANK, TABLE = 0x11, 0x4000
def off(b, a): return a if a < 0x4000 else b * 0x4000 + a - 0x4000
def r16(b, a): o = off(b, a); return rom[o] | rom[o + 1] << 8
# tile-load table: find via hook? we read the 6-byte table by scanning bank $10 for the layout the build used
import re
def tiles_for(m, ltab):
    e = rom[ltab + 6 * m: ltab + 6 * m + 6]
    if e[0] == 0: return {}
    p = off(e[0], e[1] | e[2] << 8)
    dest = rom[p] | rom[p + 1] << 8; ln = rom[p + 2] | rom[p + 3] << 8
    return {(dest - 0x8000) // 16 + i: rom[p + 4 + i * 16:p + 20 + i * 16] for i in range(ln // 16)}

# locate the load table: hook at $19ED -> call X; X contains 'ld de,table' (11 lo hi) after the a*6 code
h = rom[0x19EE] | rom[0x19EF] << 8
code = rom[h:h + 80]
i = code.find(bytes([0x29, 0x19, 0x29, 0x11]))
ltab = off(0x10, code[i + 4] | code[i + 5] << 8)

pages = []
for m in range(116):
    if m in (51, 52, 53, 54, 95, 96, 100): continue
    vram = tiles_for(m, ltab)
    p = off(MSG_BANK, r16(MSG_BANK, TABLE + 2 * m))
    cur = rom[p] | rom[p + 1] << 8; a = p + 2
    scr = {}; pg = 0
    def flush():
        pages.append((m, pg, dict(scr)))
    while True:
        c = rom[a]; a += 1
        if c == 0: break
        if c == 1:
            flush(); scr.clear(); pg += 1
            cur = rom[a + 5] | rom[a + 6] << 8; a += 7; continue
        if c == 2: cur = rom[a] | rom[a + 1] << 8; a += 2; continue
        if c == 6: a += 1; continue
        if c in (3, 4, 5): scr[cur] = ('N', c); cur += 1; continue
        scr[cur] = c; cur += 1
    flush()
S = 2
W, H = 160 * S, 48 * S
cols = 4
rows = (len(pages) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (W + 8), rows * (H + 18)), (90, 90, 90))
d = ImageDraw.Draw(sheet)
for k, (m, pg, scr) in enumerate(pages):
    vram = tiles_for(m, ltab)
    img = Image.new('RGB', (160, 48), (200, 210, 160)); px = img.load()
    for x in range(8, 40):
        for y in range(8, 40): px[x, y] = (150, 160, 120)   # portrait placeholder
    for addr, c in scr.items():
        tx = (addr - 0x9C00) % 32; ty = (addr - 0x9C00) // 32
        if isinstance(c, tuple):
            for y in range(8):
                for x in range(8): px[tx * 8 + x, ty * 8 + y] = (240, 120, 120) if (x + y) % 3 == 0 else (200, 210, 160)
            continue
        t = vram.get(c)
        if not t: continue
        for y in range(8):
            for x in range(8):
                v = (t[2 * y] >> (7 - x) & 1) | ((t[2 * y + 1] >> (7 - x) & 1) << 1)
                if v and tx < 20 and ty < 6: px[tx * 8 + x, ty * 8 + y] = (20, 40, 20)
    X = (k % cols) * (W + 8); Y = (k // cols) * (H + 18)
    d.text((X + 2, Y + 2), f'msg {m}' + (f' p{pg + 1}' if pg else ''), fill=(255, 255, 255))
    sheet.paste(img.resize((W, H), Image.NEAREST), (X, Y + 14))
sheet.save(sys.argv[2]); print(len(pages), 'pages')
