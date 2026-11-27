"""Preview the fixed screens from a built ROM. usage: preview_screens.py <built.gb> <outdir>"""
import sys
from PIL import Image, ImageDraw
rom = open(sys.argv[1], 'rb').read(); out = sys.argv[2]
def off(b, a): return a if a < 0x4000 else b * 0x4000 + a - 0x4000
def r16(b, a): o = off(b, a); return rom[o] | rom[o + 1] << 8
def block(b, a):
    o = off(b, a); d = rom[o] | rom[o + 1] << 8; l = rom[o + 2] | rom[o + 3] << 8
    return {(d - 0x8000) // 16 + i: rom[o + 4 + i * 16:o + 20 + i * 16] for i in range(l // 16)}
def draw(grid, R, C, v, scale=3):
    img = Image.new('RGB', (C * 8, R * 8), (200, 210, 160)); px = img.load()
    for r in range(R):
        for c in range(C):
            tl = grid[r * C + c]; t = v.get(tl)
            if t is None:
                if tl != 0x7C:
                    for y in range(8):
                        for x in range(8): px[c * 8 + x, r * 8 + y] = (230, 150, 150) if (x + y) % 2 else (200, 210, 160)
                continue
            for y in range(8):
                for x in range(8):
                    col = (t[2 * y] >> (7 - x) & 1) | ((t[2 * y + 1] >> (7 - x) & 1) << 1)
                    if col: px[c * 8 + x, r * 8 + y] = [(200, 210, 160), (20, 40, 20), (70, 90, 50), (130, 150, 100)][col]
    return img.resize((C * 8 * scale, R * 8 * scale), Image.NEAREST)
def sheet(imgs, name, cols=3):
    W = max(i.width for _, i in imgs) + 10; H = max(i.height for _, i in imgs) + 20
    rows = (len(imgs) + cols - 1) // cols
    s = Image.new('RGB', (cols * W, rows * H), (80, 80, 80)); d = ImageDraw.Draw(s)
    for k, (lab, im) in enumerate(imgs):
        X, Y = (k % cols) * W, (k // cols) * H
        d.text((X + 2, Y + 2), lab, fill=(255, 255, 255)); s.paste(im, (X, Y + 16))
    s.save(f'{out}/{name}.png')
# database: hooked table in bank 0 (from hook at $0A3A)
h = rom[0x0A3B] | rom[0x0A3C] << 8
code = rom[h:h + 40]; i = code.find(bytes([0x29, 0x19, 0x11])); tab = code[i + 3] | code[i + 4] << 8
imgs = []
for e in range(23):
    f = r16(15, 0x4000 + 4 * e); g = r16(15, 0x4002 + 4 * e)
    if f == 0: continue
    eb = rom[tab + 3 * e]; ea = rom[tab + 3 * e + 1] | rom[tab + 3 * e + 2] << 8
    v = block(15, 0x405C); v.update(block(eb, ea))
    o = off(15, g); R, C = rom[o], rom[o + 1]
    imgs.append((f'database {e}', draw(rom[o + 2:o + 2 + R * C], R, C, v)))
sheet(imgs, 'database')
# encounter names
h = rom[off(3, 0x4504)] | rom[off(3, 0x4505)] << 8
code = rom[h:h + 40]; i = code.find(bytes([0x29, 0x19, 0x11])); tab = code[i + 3] | code[i + 4] << 8
base = block(3, 0x5BA1); imgs = []
for n in range(9):
    v = dict(base); eb = rom[tab + 3 * n]; ea = rom[tab + 3 * n + 1] | rom[tab + 3 * n + 2] << 8; v.update(block(eb, ea))
    o = off(3, 0x6007 + 16 * n); imgs.append((f'name {n}', draw(rom[o + 2:o + 16], 1, 14, v)))
o = off(3, 0x6097); imgs.append(('label', draw(rom[o + 2:o + 10], 1, 8, base)))
# plates, prompt, attack
for k, a in enumerate((0x623A, 0x62DE, 0x6382, 0x6426, 0x64CA, 0x656E)):
    v = block(15, a); imgs.append((f'plate {k}', draw(list(range(0xEA, 0xF4)), 1, 10, v)))
v = block(15, 0x60A0)
imgs.append(('prompt', draw(rom[0x1DDA:0x1DDA + 26], 2, 13, v)))
o = off(15, 0x668C) + 2 + 40; imgs.append(('attack row', draw(rom[o:o + 20], 1, 20, v)))
# password message
v = block(5, 0x67AF)
buf = list(rom[0x1897:0x1897 + 22]) + [0xDC + i for i in range(8)] + list(rom[0x18AD:0x18AD + 19])
scr = {}; cur = buf[0] | buf[1] << 8; i = 2
while i < len(buf):
    c = buf[i]; i += 1
    if c == 0: break
    if c == 2: cur = buf[i] | buf[i + 1] << 8; i += 2; continue
    scr[cur] = c; cur += 1
g = [0x7C] * (6 * 20)
for a, c in scr.items():
    r, cc = (a - 0x9C00) // 32, (a - 0x9C00) % 32
    if r < 6 and cc < 20: g[r * 20 + cc] = c
imgs.append(('password msg', draw(g, 6, 20, v)))
sheet(imgs, 'names_plates', cols=2)
# ending
imgs = []
for blk, tbl in ((0x6B00, 0x7579), (0x6E84, 0x75AB)):
    v = block(11, blk); g = [0x7C] * (18 * 20); a = off(11, tbl)
    while not (rom[a] == 0xFF and rom[a + 1] == 0xFF):
        b = rom[a]; ad = rom[a + 1] | rom[a + 2] << 8; a += 3
        k = ad - 0x9800; r, c = k // 32, k % 32
        g[r * 20 + c] = b; g[r * 20 + c + 1] = b + 2; g[(r + 1) * 20 + c] = b + 1; g[(r + 1) * 20 + c + 1] = b + 3
    imgs.append((f'ending {blk:04X}', draw(g, 18, 20, v, 2)))
sheet(imgs, 'ending', cols=2)
