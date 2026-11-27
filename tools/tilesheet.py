import sys
from PIL import Image
# render each 16KB bank as 2bpp tiles, 32 tiles wide, 2x scale
rom = open(sys.argv[1], 'rb').read()
out = sys.argv[2]
pal = [255, 170, 85, 0]
for b in range(len(rom) // 0x4000):
    bk = rom[b*0x4000:(b+1)*0x4000]
    n = len(bk) // 16
    w, h = 32, n // 32
    img = Image.new('L', (w*8, h*8))
    px = img.load()
    for t in range(n):
        tx, ty = (t % w)*8, (t // w)*8
        for y in range(8):
            lo, hi = bk[t*16+y*2], bk[t*16+y*2+1]
            for x in range(8):
                c = ((lo >> (7-x)) & 1) | (((hi >> (7-x)) & 1) << 1)
                px[tx+x, ty+y] = pal[c]
    img = img.resize((w*16, h*16), Image.NEAREST)
    img.save(f'{out}/bank{b:02d}.png')
