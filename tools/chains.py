import sys
rom = open(sys.argv[1], 'rb').read()

def is1bpp(d):
    return all(d[i] == 0 for i in range(1, len(d), 2))

def hdr(p):
    if p + 4 > len(rom): return None
    dest = rom[p] | rom[p+1] << 8
    ln = rom[p+2] | rom[p+3] << 8
    if 0x8000 <= dest < 0x9800 and 16 <= ln <= 0x1000 and ln % 16 == 0 and dest + ln <= 0x9800:
        return dest, ln
    return None

found = []
seen = set()
for p in range(len(rom) - 4):
    h = hdr(p)
    if not h: continue
    dest, ln = h
    data = rom[p+4:p+4+ln]
    if len(data) < ln or not is1bpp(data): continue
    # must be in same bank
    if (p // 0x4000) != ((p + 4 + ln - 1) // 0x4000): continue
    found.append((p, dest, ln))

# filter: drop entries contained in another's data
good = []
for p, dest, ln in found:
    inside = any(q < p < q + 4 + l for q, d, l in found if q != p)
    if not inside:
        good.append((p, dest, ln))
for p, dest, ln in good:
    end = p + 4 + ln
    print(f'{p:06X} bank{p//0x4000:02d} cpu{0x4000 + p % 0x4000 if p >= 0x4000 else p:04X} dest={dest:04X} tile={(dest-0x8000)//16:03X} len={ln:04X} ({ln//16} tiles) end={end:06X} next4={rom[end:end+4].hex()}')
