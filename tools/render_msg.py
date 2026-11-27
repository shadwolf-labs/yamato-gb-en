"""Render message tile bytes as an image using a given VRAM tile block (from ROM chunks)."""
import sys
from PIL import Image
sys.path.insert(0, '/home/claude/tools')
rom = open(sys.argv[1], 'rb').read()
msg = int(sys.argv[2]); out = sys.argv[3]
chunks = [int(x, 16) for x in sys.argv[4].split(',')]  # chunk header offsets, applied in order

vram = {}
for p in chunks:
    dest = rom[p] | rom[p+1] << 8; ln = rom[p+2] | rom[p+3] << 8
    for i in range(ln // 16):
        vram[(dest - 0x8000)//16 + i] = rom[p+4+i*16:p+4+i*16+16]

def b1(a): return rom[a]
def r16(a): return rom[a] | rom[a+1] << 8
p = r16(0x4559 + 2*msg)
screen = {}
cur = r16(p); a = p + 2
while True:
    c = rom[a]; a += 1
    if c == 0: break
    if c == 1: a += 4; cur = r16(a+1); a += 3; continue
    if c == 2: cur = r16(a); a += 2; continue
    if c in (3, 4, 5): continue
    if c == 6: a += 1; continue
    screen[cur] = c; cur += 1
xs = [(k - 0x9800) % 32 for k in screen]; ys = [(k - 0x9800) // 32 for k in screen]
x0, y0 = min(xs), min(ys)
W, H = max(xs) - x0 + 1, max(ys) - y0 + 2
img = Image.new('L', (W*8, H*8), 255)
px = img.load(); pal = [255, 170, 85, 0]
for k, c in screen.items():
    tx, ty = (k - 0x9800) % 32 - x0, (k - 0x9800) // 32 - y0
    # signed addressing check: tiles 80-FF live at 8800-8FFF either way
    t = vram.get(c)
    if not t: continue
    for y in range(8):
        for x in range(8):
            v = (t[2*y] >> (7-x) & 1) | ((t[2*y+1] >> (7-x) & 1) << 1)
            px[tx*8+x, ty*8+y] = pal[v]
img.resize((W*32, H*32), Image.NEAREST).save(out)
