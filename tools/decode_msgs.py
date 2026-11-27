"""Decode story messages (bank 1, table $4559) using per-scene glyph blocks."""
import sys, json
sys.path.insert(0, '/home/claude/tools')
from charmap import G

rom = open(sys.argv[1], 'rb').read()
gj = json.load(open('/home/claude/out/g/glyphs.json'))
blocks = gj['blocks']
BLK = ['005302', '005706', '005B0A', '005F0E', '006312', '006716', '006B1A', '006F1E', '007262', '007576', '0077EA']

def b1(a): return rom[0x4000 + a - 0x4000]
def r16(a): return b1(a) | b1(a+1) << 8

F13 = dict(zip(range(0xAA, 0x100), "ぜぞやゆテノザバあないうえかきくこさしすせそたちつてとにのはへほまめもよらりるれをんゃゅょっがぎげじだでどばびぶぼアイエクコサシスタツトニネフマミムメヤ0123456789"))
OVERRIDE = {0: '011EE6', 1: '011EE6', 2: '011EE6', 3: '011EE6', 69: '011EE6', 49: 'F13'}

def tilemap_for(fi):
    # accumulate: blocks with partial loads overwrite on top of previous? use just this block plus digits
    m = {}
    for t, g in blocks[BLK[fi]]:
        m[t] = G[g]
    for i in range(10):
        m[0xF6 + i] = str(i) if 0xF6 + i not in m else m[0xF6 + i]
    m[0x7C] = '　'; m[0x7D] = '　'; m[0x7E] = '　'; m[0x7F] = '　'
    return m

N = 116
out = []
for i in range(N):
    p = r16(0x4559 + 2*i)
    fi = b1(0x5292 + i - 4) if i >= 4 else None
    tm = tilemap_for(fi) if fi is not None and fi < len(BLK) else {}
    if i in OVERRIDE:
        if OVERRIDE[i] == 'F13':
            tm = dict(F13); tm[0x7C] = '　'
        else:
            tm = {t: G[g] for t, g in blocks[OVERRIDE[i]]}; tm[0x7C] = '　'
            for d in range(10): tm.setdefault(0xF6 + d, str(d))
    a = p
    cur = r16(a); a += 2
    s = f'[{cur:04X}]'
    raw = []
    while True:
        c = b1(a); a += 1
        if c == 0: break
        if c == 1:
            fa, ln, v, na = r16(a), r16(a+2), b1(a+4), r16(a+5); a += 7
            s += f'<CLR {fa:04X} {ln} {v:02X}>[{na:04X}]'
        elif c == 2:
            na = r16(a); a += 2; s += f'\n  [{na:04X}]'
        elif c in (3, 4, 5):
            s += f'<N{c-3}>'
        elif c == 6:
            s += f'<SPD {b1(a)}>'; a += 1
        else:
            s += tm.get(c, f'{{{c:02X}}}')
    out.append((i, p, a, fi, s))
    print(f'--- msg {i}  ${p:04X}-${a:04X}  font={fi}\n  {s}')
