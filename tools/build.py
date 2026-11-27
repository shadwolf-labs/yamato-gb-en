"""Build the English Game Boy Yamato ROM.
usage: build.py <original.gb> <out.gb>

What it does (see notes/ANALYSIS.md):
  * expands the ROM from 256 KB to 512 KB (MBC1, header $148 = $04); new data goes in banks $10-$1F
  * title screen: English logo (Lato Black Italic, white + black outline + dark shadow) and a credit line
  * opening narration: English, pre-drawn per screen in the pixel font, tiles loaded before each message
  * fixes header and global checksums
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'script'))
import pixfont
from opening_en import OPENING

LOGO_FONT = os.path.join(HERE, 'fonts', 'Lato-BlackItalic.ttf')
CREDIT = 'Translation by shadwolf-labs'


# ---------------------------------------------------------------- ROM helpers
class Rom:
    def __init__(self, data):
        self.d = bytearray(data)

    def expand(self, size):
        self.d += b'\xff' * (size - len(self.d))
        self.d[0x148] = {0x40000: 3, 0x80000: 4, 0x100000: 5}[size]

    @staticmethod
    def off(bank, addr):
        return addr if addr < 0x4000 else bank * 0x4000 + addr - 0x4000

    def put(self, bank, addr, data):
        o = self.off(bank, addr)
        self.d[o:o + len(data)] = bytes(data)

    def get(self, bank, addr, n):
        o = self.off(bank, addr)
        return bytes(self.d[o:o + n])

    def r16(self, bank, addr):
        b = self.get(bank, addr, 2)
        return b[0] | b[1] << 8

    def checksums(self):
        x = 0
        for b in self.d[0x134:0x14D]:
            x = (x - b - 1) & 0xFF
        self.d[0x14D] = x
        s = (sum(self.d) - self.d[0x14E] - self.d[0x14F]) & 0xFFFF
        self.d[0x14E] = s >> 8; self.d[0x14F] = s & 0xFF


class Space:
    """Simple allocator over free regions [(bank, start, end)]."""
    def __init__(self, regions):
        self.r = [list(x) for x in regions]

    def alloc(self, n, bank=None):
        for reg in self.r:
            if bank is not None and reg[0] != bank:
                continue
            if reg[2] - reg[1] >= n:
                a = reg[1]; reg[1] += n
                return reg[0], a
        raise RuntimeError(f'no space for {n} bytes (bank {bank})')


def lo(x): return x & 0xFF
def hi(x): return (x >> 8) & 0xFF


# ---------------------------------------------------------------- tile helpers
def tile_bytes(px, mapping):
    """px: 8x8 list of colour ids; mapping: colour id -> 2-bit GB colour. -> 16 bytes."""
    out = []
    for y in range(8):
        l = h = 0
        for x in range(8):
            c = mapping[px[y][x]]
            l |= (c & 1) << (7 - x); h |= ((c >> 1) & 1) << (7 - x)
        out += [l, h]
    return bytes(out)


def cut_tiles(img_rows, W, H, mapping):
    """img_rows[y][x] colour ids, W,H multiples of 8 -> list of 16-byte tiles, row-major."""
    tiles = []
    for ty in range(H // 8):
        for tx in range(W // 8):
            px = [[img_rows[ty * 8 + y][tx * 8 + x] for x in range(8)] for y in range(8)]
            tiles.append(tile_bytes(px, mapping))
    return tiles


# ---------------------------------------------------------------- title screen
def title_logo():
    """144x56 logo (cols 1-18, rows 1-7). Returns rows of ids: 0 bg, 'w' white, 'k' outline, 's' shadow."""
    W, H = 144, 56
    img = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(img)

    def put(text, box, size):
        x0, y0, x1, y1 = box
        while True:
            f = ImageFont.truetype(LOGO_FONT, size); bb = dr.textbbox((0, 0), text, font=f)
            if bb[2] - bb[0] <= x1 - x0 and bb[3] - bb[1] <= y1 - y0:
                break
            size -= 1
        tx = x0 + (x1 - x0 - (bb[2] - bb[0])) // 2 - bb[0]
        ty = y0 + (y1 - y0 - (bb[3] - bb[1])) // 2 - bb[1]
        dr.text((tx, ty), text, font=f, fill=255)
    put('SPACE BATTLESHIP', (2, 1, 142, 15), 16)
    put('YAMATO', (0, 16, 143, 54), 48)
    g = img.point(lambda v: 255 if v >= 120 else 0).load()
    out = [[0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if g[x, y]:
                out[y][x] = 'w'
            elif any(0 <= x + dx < W and 0 <= y + dy < H and g[x + dx, y + dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                out[y][x] = 'k'
    # drop shadow one pixel down-right, only where nothing else is drawn
    for y in range(H - 1, 0, -1):
        for x in range(W - 1, 0, -1):
            if out[y][x] == 0 and out[y - 1][x - 1] in ('w', 'k'):
                out[y][x] = 's'
    return out


def patch_title(rom, space, tramp):
    BANK5 = 5
    BLOCK = 0x6094          # glyph block: dest $9000, $510 bytes = tiles $00-$50 (signed addressing)
    GRID = 0x65A8           # [rows=$12][cols=$14] tilemap
    # title tile colours (BGP $6C): 0 = background (lightest), 1 = black, 2 = dark, 3 = light
    MAP = {0: 0, 'w': 0, 'k': 1, 's': 2, 'b': 1}
    logo = title_logo()
    tiles = cut_tiles(logo, 144, 56, MAP)           # 18 x 7
    w, rows = pixfont.render(CREDIT)
    crow = [[0] * 160 for _ in range(8)]
    x0 = (160 - w) // 2
    for y in range(8):
        for x in range(w):
            if rows[y][x]:
                crow[y][x0 + x] = 'b'
    ctiles = cut_tiles(crow, 160, 8, MAP)          # 20 x 1
    blank = bytes(16)
    # tile slots: in-place in the original block (old logo tiles) and two extra ranges
    inplace = list(range(0x00, 0x10)) + list(range(0x1E, 0x4A))
    extra1 = list(range(0x51, 0x7C))               # $9510-$97BF (free on the title screen)
    extra2 = list(range(0xD1, 0x100))              # $8D10-$8FFF (free on the title screen)
    slots = inplace + extra1 + extra2
    uniq = {}
    def idx(t):
        if t == blank:
            return 0x7C
        if t not in uniq:
            if len(uniq) >= len(slots):
                raise RuntimeError('title: out of tile slots')
            uniq[t] = slots[len(uniq)]
        return uniq[t]
    logo_map = [idx(t) for t in tiles]
    credit_map = [idx(t) for t in ctiles]
    print(f'title: {len(uniq)} unique tiles of {len(slots)} slots')
    # write in-place tiles into the original block
    blk = bytearray(rom.get(BANK5, BLOCK, 4 + 0x510))
    for t, s in uniq.items():
        if s in inplace:
            blk[4 + s * 16:4 + s * 16 + 16] = t
    rom.put(BANK5, BLOCK, blk)
    # extra blocks in a new bank
    extra_blocks = []
    for rng, base in ((extra1, 0x9000), (extra2, 0x8000)):
        used = [s for s in rng if s in uniq.values()]
        if not used:
            continue
        first, last = used[0], used[-1]
        data = bytearray()
        for s in range(first, last + 1):
            t = next((k for k, v in uniq.items() if v == s), blank)
            data += t
        dest = base + first * 16
        b, a = space.alloc(4 + len(data), bank=0x10)
        rom.put(b, a, bytes([lo(dest), hi(dest), lo(len(data)), hi(len(data))]) + data)
        extra_blocks.append(a)
    # tilemap: logo rows 1-7 cols 1-18, copyright rows moved up one, credit on row 17
    grid = bytearray(rom.get(BANK5, GRID, 2 + 18 * 20))
    R, C = grid[0], grid[1]
    assert (R, C) == (18, 20)
    cell = lambda r, c: 2 + r * 20 + c
    for r in range(1, 10):
        for c in range(20):
            grid[cell(r, c)] = 0x7C
    for r in range(7):
        for c in range(18):
            grid[cell(1 + r, 1 + c)] = logo_map[r * 18 + c]
    old = [bytes(grid[cell(r, 0):cell(r, 20)]) for r in (15, 16)]
    grid[cell(14, 0):cell(14, 20)] = old[0]
    grid[cell(15, 0):cell(15, 20)] = old[1]
    grid[cell(16, 0):cell(16, 20)] = bytes([0x7C] * 20)
    grid[cell(17, 0):cell(17, 20)] = bytes(credit_map)
    rom.put(BANK5, GRID, grid)
    # hook: bank 5 $674F "call $039F" -> call TITLE_HOOK (bank 0)
    code = [0xCD, 0x9F, 0x03]                       # call $039F (original block, bank 5 still mapped)
    code += tramp.switch(0x10)
    for a in extra_blocks:
        code += [0x11, lo(a), hi(a), 0xCD, 0x9F, 0x03]  # ld de,blk ; call $039F
    code += tramp.restore() + [0xC9]
    hook = tramp.place(code)
    assert rom.get(BANK5, 0x674F, 3) == bytes([0xCD, 0x9F, 0x03])
    rom.put(BANK5, 0x674F, [0xCD, lo(hook), hi(hook)])


# ---------------------------------------------------------------- opening narration
def patch_opening(rom, space, tramp):
    ORDER = [51, 52, 53, 54, 95, 96, 100]          # as listed at $232D
    LINES = [0x9962, 0x99A2, 0x99E2, 0x9A22]
    BLANK = 0x7E                                    # the intro clears the text area with tile $7E
    # narration palette: background = colour 2 (dark), text = colour 0 (light), hi plane only
    MAP = {0: 2, 1: 0}
    table = []
    msgs = {}
    for m in ORDER:
        lines = OPENING[m]
        assert len(lines) <= 4
        uniq = {}
        enc_lines = []
        for li, text in enumerate(lines):
            w, rows = pixfont.render(text)
            if w > 144:
                raise RuntimeError(f'opening msg {m} line too long ({w}px): {text}')
            nt = (w + 1 + 7) // 8                    # 1 px left margin
            img = [[0] * (nt * 8) for _ in range(8)]
            for y in range(8):
                for x in range(w):
                    img[y][x + 1] = rows[y][x]
            ts = cut_tiles(img, nt * 8, 8, MAP)
            enc = []
            for t in ts:
                if t == tile_bytes([[0] * 8] * 8, MAP):
                    enc.append(BLANK); continue
                if t not in uniq:
                    uniq[t] = 0x80 + len(uniq)
                enc.append(uniq[t])
            enc_lines.append(enc)
        if len(uniq) > 81:
            raise RuntimeError(f'opening msg {m}: {len(uniq)} tiles > 81')
        # tile block -> bank $10
        data = b''.join(sorted(uniq, key=lambda t: uniq[t]))
        b, a = space.alloc(4 + len(data), bank=0x10)
        rom.put(b, a, bytes([0x00, 0x88, lo(len(data)), hi(len(data))]) + data)
        table.append(a)
        # message bytes: [addr] tiles (02 addr tiles)* 00
        mb = [lo(LINES[0]), hi(LINES[0])]
        for li, enc in enumerate(enc_lines):
            if li:
                mb += [0x02, lo(LINES[li]), hi(LINES[li])]
            mb += enc
        mb += [0x00]
        msgs[m] = bytes(mb)
        print(f'opening msg {m}: {len(uniq)} tiles, {len(mb)} bytes')
    # pointer table (by intro index $CD48) in bank $10
    tb, ta = space.alloc(2 * len(table), bank=0x10)
    rom.put(tb, ta, b''.join(bytes([lo(a), hi(a)]) for a in table))
    # hook at $2317: "ld a,(hl) ; ld ($D215),a" -> "call OPEN_HOOK ; nop"
    code = [0x7E, 0xEA, 0x15, 0xD2]                 # ld a,(hl) ; ld ($D215),a
    code += [0xFA, 0x48, 0xCD,                      # ld a,($CD48)
             0x87, 0x5F, 0x16, 0x00]                # add a,a ; ld e,a ; ld d,0
    code += tramp.switch(0x10)
    code += [0x21, lo(ta), hi(ta),                  # ld hl,table
             0x19, 0x2A, 0x56, 0x5F,                # add hl,de ; ld a,(hl+) ; ld d,(hl) ; ld e,a
             0xCD, 0x9F, 0x03]                      # call $039F
    code += tramp.restore() + [0xC9]
    hook = tramp.place(code)
    assert rom.get(0, 0x2317, 4) == bytes([0x7E, 0xEA, 0x15, 0xD2])
    rom.put(0, 0x2317, [0xCD, lo(hook), hi(hook), 0x00])
    return msgs


# ---------------------------------------------------------------- story dialogue
MSG_BANK = 0x11
MSG_TABLE = 0x4000
N_MSG = 128


def patch_dialogue(rom, space, tramp, opening_msgs):
    import dialogue as D
    from dialogue_en import DIALOGUE, DAYS
    MAP = {0: 0, 1: 1}       # dialogue fonts: ink = colour 1 (black), background colour 0
    texts = dict(DIALOGUE); texts[49] = DAYS
    msg_bytes = {}
    load = {}                # msg -> (bank, addr, fill addr, rows)
    report = []
    for m in range(116):
        if m in opening_msgs:
            msg_bytes[m] = opening_msgs[m]; continue
        if m not in texts:
            raise RuntimeError(f'msg {m} has no English')
        o = D.parse_original(rom, m)
        first, last = D.tile_range(rom, m)
        if m == 49:
            text = texts[m].replace('destroyed in', 'destroyed\nin')
        else:
            text = texts[m]
        mb, data, n, cap, pages = D.encode_message(text, o['prefix'], o['cursor'], o['suffix'],
                                                   first, last, MAP, tile_bytes, f'msg {m}')
        msg_bytes[m] = mb
        dest = 0x8000 + first * 16
        bb, ba = alloc_any(space, 4 + len(data))
        rom.put(bb, ba, bytes([lo(dest), hi(dest), lo(len(data)), hi(len(data))]) + data)
        cur = o['cursor']
        rows = 6 - ((cur - 0x9C00) >> 5)
        load[m] = (bb, ba, cur, rows)
        report.append((m, n, cap, len(pages), pages))
    # messages + table into MSG_BANK
    rom.put(MSG_BANK, MSG_TABLE, b'\x00' * (2 * N_MSG))
    space_m = Space([(MSG_BANK, MSG_TABLE + 2 * N_MSG, 0x8000)])
    for m, mb in msg_bytes.items():
        b, a = space_m.alloc(len(mb))
        rom.put(b, a, mb)
        rom.put(MSG_BANK, MSG_TABLE + 2 * m, [lo(a), hi(a)])
    # tile-load table in bank $10: 6 bytes per message: bank, block lo, hi, fill lo, hi, rows
    tb, ta = space.alloc(6 * N_MSG, bank=0x10)
    tab = bytearray(6 * N_MSG)
    for m, (bb, ba, cur, rows) in load.items():
        tab[6 * m:6 * m + 6] = bytes([bb, lo(ba), hi(ba), lo(cur), hi(cur), rows])
    rom.put(tb, ta, tab)
    # printer: bank $01 -> MSG_BANK, table $4559 -> MSG_TABLE
    assert rom.get(0, 0x19D8, 2) == bytes([0x3E, 0x01]) and rom.get(0, 0x19F4, 3) == bytes([0x21, 0x59, 0x45])
    rom.put(0, 0x19D9, [MSG_BANK])
    rom.put(0, 0x19F5, [lo(MSG_TABLE), hi(MSG_TABLE)])
    # hook at $19ED ('ld de,$C8E8', a = message number)
    sw = tramp.switch(0x10); rs = tramp.restore()
    # a*6: hl = a; de = a; hl = 2a; hl = 3a (add de); hl = 6a (add hl,hl)
    calc = [0x6F, 0x26, 0x00, 0x5D, 0x54,                        # ld l,a ; ld h,0 ; ld e,l ; ld d,h
            0x29, 0x19, 0x29,                                    # add hl,hl ; add hl,de ; add hl,hl  (6a)
            0x11, lo(ta), hi(ta), 0x19]                          # ld de,table ; add hl,de  (before the bank switch: it uses a)
    body = [0x2A, 0xB7]                                          # ld a,(hl+) ; or a
    rest = [0x5E, 0x23, 0x56, 0x23,                              # ld e,(hl) ; inc hl ; ld d,(hl) ; inc hl
            0xF5, 0xD5,                                          # push af (bank) ; push de (block)
            0x2A, 0x4F, 0x2A, 0x47, 0x7E,                        # ld a,(hl+) ; ld c,a ; ld a,(hl+) ; ld b,a ; ld a,(hl)  (bc=fill addr, a=rows)
            0x60, 0x69,                                          # ld h,b ; ld l,c   (hl = fill addr)
            0x47, 0x0E, 0x14,                                    # ld b,a (rows) ; ld c,$14 (cols)
            0x3E, BLANK, 0xCD, 0x2D, 0x03,                       # ld a,$7C ; call $032D (fill)
            0xD1, 0xF1,                                          # pop de ; pop af
            0xEA, 0x42, 0xD2, 0xEA, 0x00, 0x21,                  # ld ($D242),a ; ld ($2100),a
            0xCD, 0x9F, 0x03]                                    # call $039F
    code = [0xF5, 0xE5] + calc + sw + body + [0x28, len(rest)] + rest + rs + [0xE1, 0xF1, 0x11, 0xE8, 0xC8, 0xC9]
    hook = tramp.place(code)
    assert rom.get(0, 0x19ED, 3) == bytes([0x11, 0xE8, 0xC8])
    rom.put(0, 0x19ED, [0xCD, lo(hook), hi(hook)])
    # the original per-scene Japanese font loads are no longer needed (and on the $26C6 path the load runs
    # after the printer has started, overwriting our tiles): remove them
    for a in (0x176B, 0x2708):
        assert rom.get(0, a, 3) == bytes([0xCD, 0x9F, 0x03])
        rom.put(0, a, [0x00, 0x00, 0x00])
    return report


BLANK = 0x7C


def alloc_any(space, n):
    for b in range(0x12, 0x20):
        try:
            return space.alloc(n, bank=b)
        except RuntimeError:
            continue
    raise RuntimeError('out of ROM space')


class Tramp:
    """Bank-0 code area ($3E00-$3FFF, free in the original)."""
    def __init__(self, rom, start=0x3C90, end=0x4000):
        self.rom = rom; self.pc = start; self.end = end
        assert all(b == 0xFF for b in rom.get(0, start, end - start))

    @staticmethod
    def switch(bank):
        # save current bank state ($D242 = mapped bank, $D243 = rst $08 return bank), map `bank`
        return [0xFA, 0x42, 0xD2, 0xF5,             # ld a,($D242) ; push af
                0xFA, 0x43, 0xD2, 0xF5,             # ld a,($D243) ; push af
                0x3E, bank, 0xEA, 0x42, 0xD2,       # ld a,bank ; ld ($D242),a
                0xEA, 0x00, 0x21]                   # ld ($2100),a

    @staticmethod
    def switch_from_stack():
        # bank number was pushed with 'push af'; keeps de/hl
        return [0xC1,                                       # pop bc (b = bank)
                0xFA, 0x42, 0xD2, 0xF5,                     # ld a,($D242) ; push af
                0xFA, 0x43, 0xD2, 0xF5,                     # ld a,($D243) ; push af
                0x78, 0xEA, 0x42, 0xD2,                     # ld a,b ; ld ($D242),a
                0xEA, 0x00, 0x21]                           # ld ($2100),a

    @staticmethod
    def restore():
        return [0xF1, 0xEA, 0x43, 0xD2,             # pop af ; ld ($D243),a
                0xF1, 0xEA, 0x42, 0xD2,             # pop af ; ld ($D242),a
                0xEA, 0x00, 0x21]                   # ld ($2100),a

    def place(self, code):
        a = self.pc
        if a + len(code) > self.end:
            raise RuntimeError('bank 0 code area full')
        self.rom.put(0, a, code); self.pc += len(code)
        return a


def main(src, dst):
    rom = Rom(open(src, 'rb').read())
    assert len(rom.d) == 0x40000
    rom.expand(0x80000)
    space = Space([(0x10, 0x4000, 0x8000)] + [(b, 0x4000, 0x8000) for b in range(0x12, 0x20)])
    tramp = Tramp(rom)
    patch_title(rom, space, tramp)
    opening = patch_opening(rom, space, tramp)
    report = patch_dialogue(rom, space, tramp, opening)
    import screens
    B = sys.modules[__name__]
    for line in (screens.patch_database(rom, space, tramp, B) + screens.patch_encounter(rom, space, tramp, B)
                 + screens.patch_stage(rom, B) + screens.patch_debug(rom, B) + screens.patch_battle(rom, space, tramp, B) + screens.patch_password(rom, B) + screens.patch_ending(rom, B)):
        print(line)
    for m, n, cap, np_, pages in report:
        flag = '  <-- tight' if n > cap - 4 else ''
        print(f'msg {m:3d}: {n:2d}/{cap} tiles, {np_} page(s){flag}')
    print('bank 0 code used up to', hex(tramp.pc))
    rom.checksums()
    open(dst, 'wb').write(rom.d)
    print('wrote', dst, len(rom.d))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
