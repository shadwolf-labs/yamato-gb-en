import sys
# find runs of 1bpp-style tiles (2bpp where one plane is all zero or planes identical)
rom = open(sys.argv[1], 'rb').read()
minrun = int(sys.argv[2]) if len(sys.argv) > 2 else 16

def kind(t):
    lo = t[0::2]; hi = t[1::2]
    if all(b == 0 for b in t): return 'blank'
    if all(b == 0 for b in hi): return 'c1'
    if all(b == 0 for b in lo): return 'c2'
    if lo == hi: return 'c3'
    return None

# scan with 16-byte alignment at every possible phase (0..15) is costly; tiles usually 16-aligned
for phase in range(0, 16):
    i = phase
    while i + 16 <= len(rom):
        k = kind(rom[i:i+16])
        if k and k != 'blank':
            j = i; kinds = {}
            while j + 16 <= len(rom):
                kk = kind(rom[j:j+16])
                if not kk or (kk != 'blank' and kk != k):
                    break
                kinds[kk] = kinds.get(kk, 0) + 1
                j += 16
            n = (j - i) // 16
            if n >= minrun:
                print(f'phase{phase:2d} {i:06X}-{j:06X} bank{i//0x4000:02d} tiles={n} kinds={kinds}')
            i = j if j > i else i + 16
        else:
            i += 16
