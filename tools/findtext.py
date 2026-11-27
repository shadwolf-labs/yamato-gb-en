import sys
rom = open(sys.argv[1], 'rb').read()
lo = int(sys.argv[2], 16)  # lowest tile index used by text
# scan for positions where newly-seen bytes >= lo appear in strictly increasing order lo, lo+1, ...
hits = []
p = 0
while p < len(rom):
    if rom[p] != lo:
        p += 1; continue
    nxt = lo + 1; q = p + 1; seen = {lo}; bad = 0
    while q < len(rom) and q - p < 400:
        b = rom[q]
        if b >= lo and b not in seen:
            if b == nxt:
                seen.add(b); nxt += 1
            else:
                break
        q += 1
    n = nxt - lo
    if n >= 12:
        hits.append((p, n, q - p))
    p += 1
for h in hits:
    print(f'{h[0]:06X} new={h[1]} span={h[2]}')
