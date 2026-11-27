"""Fixed screens: enemy database, encounter name plates, stage plates, stage-start prompt, password message,
ending card. Uses helpers from build.py (passed in as `B`)."""
import pixfont
from screens_en import (DATABASE, ENCOUNTER, BLACK_TIGER, STAGE_PLATES, PROMPT, ATTACK, PASSWORD, ENDING,
                        PANEL_LABELS, DEBUG_TOGGLE, BATTLE_WEAPON, BATTLE_FIRE)

BLANK = 0x7C


def text_tiles(text, B, mapping, lead=1, width_tiles=None, center=False):
    """Render text -> list of 16-byte tiles."""
    w, rows = pixfont.render(text) if text else (0, [[0]] * 8)
    nt = width_tiles or max(1, (lead + w + 7) // 8)
    x0 = ((nt * 8 - w) // 2) if center else lead
    if x0 + w > nt * 8:
        raise RuntimeError(f'text too wide for {nt} tiles: {text}')
    img = [[0] * (nt * 8) for _ in range(8)]
    for y in range(8):
        for x in range(w):
            img[y][x0 + x] = rows[y][x]
    return B.cut_tiles(img, nt * 8, 8, mapping)


class TileAlloc:
    def __init__(self, slots, blank, name):
        self.slots = list(slots); self.map = {}; self.blank = blank; self.name = name

    def idx(self, t):
        if t == self.blank:
            return BLANK
        if t not in self.map:
            if len(self.map) >= len(self.slots):
                raise RuntimeError(f'{self.name}: out of tiles ({len(self.slots)})')
            self.map[t] = self.slots[len(self.map)]
        return self.map[t]

    def data_contiguous(self):
        """-> (first tile, bytes) covering the used slots contiguously."""
        if not self.map:
            return None, b''
        inv = {v: k for k, v in self.map.items()}
        lo_, hi_ = min(inv), max(inv)
        return lo_, b''.join(inv.get(s, self.blank) for s in range(lo_, hi_ + 1))


def bank0_table(tramp, entries):
    """entries: list of (bank, addr) or None -> address of a 3-byte table in bank 0."""
    data = []
    for e in entries:
        data += [0, 0, 0] if e is None else [e[0], e[1] & 0xFF, e[1] >> 8]
    return tramp.place(data)


def load_from_table_code(tramp, table, index_code, fallback_jp=None):
    """Code: index (0..) in a via index_code; look up 3-byte entry; if bank != 0 switch, call $039F with the
    entry's address, restore. de is preserved for the fallback (jp $039F with original de) when bank == 0."""
    c = [0xD5]                                                  # push de (original block)
    c += index_code                                             # -> a = index
    c += [0x6F, 0x26, 0x00, 0x5D, 0x54, 0x29, 0x19,             # hl = 3a
          0x11, table & 0xFF, table >> 8, 0x19,                 # hl += table
          0x7E, 0xB7]                                           # ld a,(hl) ; or a
    skip_pos = len(c); c += [0x28, 0x00]                        # jr z, fallback
    c += [0x23, 0x5E, 0x23, 0x56]                               # inc hl ; ld e,(hl) ; inc hl ; ld d,(hl)
    c += [0xF5]                                                 # push af (bank)
    c += tramp.switch_from_stack()
    c += [0xCD, 0x9F, 0x03]                                     # call $039F
    c += tramp.restore()
    c += [0xD1, 0xC9]                                           # pop de (discard) ; ret
    fb = len(c)
    c[skip_pos + 1] = fb - (skip_pos + 2)
    c += [0xD1]                                                 # pop de
    c += [0xC3, 0x9F, 0x03] if fallback_jp is None else fallback_jp
    return c


# ---------------------------------------------------------------- database (bank 15 $4000)
def patch_database(rom, space, tramp, B):
    BANK = 15
    MAP = {0: 0, 1: 1}
    blank = B.tile_bytes([[0] * 8 for _ in range(8)], MAP)
    entries = []
    report = []
    done_grids = {}
    for i in range(23):
        f = rom.r16(BANK, 0x4000 + 4 * i); g = rom.r16(BANK, 0x4002 + 4 * i)
        if f == 0 or i not in DATABASE:
            entries.append(None); continue
        dest = rom.r16(BANK, f)
        first = (dest - 0x8000) // 16
        R, C = rom.get(BANK, g, 2)
        grid = [[BLANK] * C for _ in range(R)]
        al = TileAlloc(range(first, 0xF6), blank, f'database {i}')
        for row, col, text in DATABASE[i]:
            maxw = C - col
            ts = text_tiles(text, B, MAP, lead=0 if len(text) == 1 else 1)
            if len(ts) > maxw:
                raise RuntimeError(f'database {i}: "{text}" too wide')
            for k, t in enumerate(ts):
                grid[row][col + k] = al.idx(t)
        flat = bytes(x for r in grid for x in r)
        if g in done_grids and done_grids[g] != flat:
            raise RuntimeError(f'database {i}: shared grid differs')
        done_grids[g] = flat
        rom.put(BANK, g + 2, flat)
        t0, data = al.data_contiguous()
        d = 0x8000 + t0 * 16
        bb, ba = B.alloc_any(space, 4 + len(data))
        rom.put(bb, ba, bytes([d & 0xFF, d >> 8, len(data) & 0xFF, len(data) >> 8]) + data)
        entries.append((bb, ba))
        report.append(f'database {i}: {len(al.map)}/{0xF6 - first} tiles')
    table = bank0_table(tramp, entries)
    idx = [0xFA, 0x0B, 0xD2]                                    # ld a,($D20B)
    hook = tramp.place(load_from_table_code(tramp, table, idx))
    assert rom.get(0, 0x0A3A, 3) == bytes([0xCD, 0x9F, 0x03])
    rom.put(0, 0x0A3A, [0xCD, hook & 0xFF, hook >> 8])
    return report


# ---------------------------------------------------------------- encounter screen (bank 3)
def patch_encounter(rom, space, tramp, B):
    BANK = 3
    MAP = {0: 0, 1: 1}
    blank = B.tile_bytes([[0] * 8 for _ in range(8)], MAP)
    FONT = 0x5BA1                                    # dest $8C50 = tile $C5, 59 tiles; $C8-$CF are graphics
    free = [0xC5, 0xC6, 0xC7] + list(range(0xD0, 0x100))
    al = TileAlloc(free, blank, 'encounter label')
    # fixed label grid $6097 (1x8): Black Tiger
    ts = text_tiles(BLACK_TIGER, B, MAP, width_tiles=8, center=True)
    rom.put(BANK, 0x6097 + 2, bytes(al.idx(t) for t in ts))
    blk = bytearray(rom.get(BANK, FONT, 4 + 59 * 16))
    for t, s in al.map.items():
        o = 4 + (s - 0xC5) * 16
        blk[o:o + 16] = t
    rom.put(BANK, FONT, blk)
    used = set(al.map.values())
    name_slots = [s for s in free if s not in used and s > max(used)]
    entries = []
    for n, name in enumerate(ENCOUNTER):
        nal = TileAlloc(name_slots, blank, f'encounter name {n}')
        ts = text_tiles(name, B, MAP, width_tiles=14, center=True)
        rom.put(BANK, 0x6007 + 16 * n + 2, bytes(nal.idx(t) for t in ts))
        t0, data = nal.data_contiguous()
        d = 0x8000 + t0 * 16
        bb, ba = B.alloc_any(space, 4 + len(data))
        rom.put(bb, ba, bytes([d & 0xFF, d >> 8, len(data) & 0xFF, len(data) >> 8]) + data)
        entries.append((bb, ba))
    table = bank0_table(tramp, entries)
    # hook replaces 'ld hl,$9843 ; call $02F9' at bank 3 $4503 (de = name grid $6007 + 16n)
    c = [0xD5,                                                  # push de
         0x7B, 0xCB, 0x37, 0xE6, 0x0F,                          # ld a,e ; swap a ; and $0F  -> n
         0x6F, 0x26, 0x00, 0x5D, 0x54, 0x29, 0x19,              # hl = 3n
         0x11, table & 0xFF, table >> 8, 0x19,                  # hl += table
         0x7E, 0x23, 0x5E, 0x23, 0x56, 0xF5]                    # a=bank ; de=addr ; push af
    c += tramp.switch_from_stack()
    c += [0xCD, 0x9F, 0x03] + tramp.restore()
    c += [0xD1, 0x21, 0x43, 0x98, 0xC3, 0xF9, 0x02]             # pop de ; ld hl,$9843 ; jp $02F9
    hook = tramp.place(c)
    assert rom.get(BANK, 0x4503, 6) == bytes([0x21, 0x43, 0x98, 0xCD, 0xF9, 0x02])
    rom.put(BANK, 0x4503, [0xCD, hook & 0xFF, hook >> 8, 0x00, 0x00, 0x00])
    return [f'encounter label {len(al.map)} tiles, names use {name_slots[0]:02X}-']


# ---------------------------------------------------------------- stage plates, prompt, battle start (bank 15)
def patch_stage(rom, B):
    BANK = 15
    MAP = {0: 0, 1: 1}
    for n, (a, text) in enumerate(zip((0x623A, 0x62DE, 0x6382, 0x6426, 0x64CA, 0x656E), STAGE_PLATES)):
        ts = text_tiles(text, B, MAP, width_tiles=10, center=True)
        assert rom.r16(BANK, a + 2) == 0xA0
        rom.put(BANK, a + 4, b''.join(ts))
    # prompt + "commence attack" share block $60A0 (tiles $C0-$D3 text, $D4-$D7 graphics)
    blank = B.tile_bytes([[0] * 8 for _ in range(8)], MAP)
    al = TileAlloc(range(0xC0, 0xD4), blank, 'prompt')
    p = text_tiles(PROMPT, B, MAP, width_tiles=13)
    row1 = [al.idx(t) for t in p]
    rom.put(0, 0x1DDA, bytes(row1 + [BLANK] * 13))
    # 668C grid: 6x20, text at row 2 cols 7-16 (10 cells)
    at = text_tiles(ATTACK, B, MAP, width_tiles=12, center=True)
    g = 0x668C + 2 + 2 * 20 + 6
    assert rom.get(BANK, g + 1, 1)[0] == 0xC0
    rom.put(BANK, g, bytes(al.idx(t) for t in at))
    blk = bytearray(rom.get(BANK, 0x60A0, 4 + 0x180))
    for t, s in al.map.items():
        blk[4 + (s - 0xC0) * 16:4 + (s - 0xC0) * 16 + 16] = t
    rom.put(BANK, 0x60A0, blk)
    # stage panel left labels: 14-tile blocks at $DC (2x2 icon, then the 10-tile label at $E0-$E9)
    for a, text in PANEL_LABELS.items():
        assert rom.get(BANK, a, 4) == bytes([0xC0, 0x8D, 0xE0, 0x00])
        rom.put(BANK, a + 4 + 4 * 16, b''.join(text_tiles(text, B, MAP, width_tiles=10, center=True)))
    return [f'prompt/attack: {len(al.map)}/20 tiles']


# ---------------------------------------------------------------- hidden debug screen (mode 9)
def patch_debug(rom, B):
    MAP = {0: 0, 1: 1}
    blank = B.tile_bytes([[0] * 8 for _ in range(8)], MAP)
    al = TileAlloc(range(0xAA, 0xB2), blank, 'debug toggle')     # bank 13 font block $7A54 (tiles $AA-)
    for a, text in zip((0x24B2, 0x24B6), DEBUG_TOGGLE):
        rom.put(0, a, bytes(al.idx(t) for t in text_tiles(text, B, MAP, width_tiles=4)))
    blk = bytearray(rom.get(13, 0x7A54, 4 + 86 * 16))
    assert blk[:2] == bytes([0xA0, 0x8A])
    for t, sl in al.map.items():
        blk[4 + (sl - 0xAA) * 16:4 + (sl - 0xAA) * 16 + 16] = t
    rom.put(13, 0x7A54, blk)
    return [f'debug toggle: {len(al.map)}/8 tiles']


# ---------------------------------------------------------------- password message (msg $7E)
def patch_password(rom, B):
    BANK = 5
    MAP = {0: 0, 1: 1}
    blank = B.tile_bytes([[0] * 8 for _ in range(8)], MAP)
    al = TileAlloc(range(0xB3, 0xCF), blank, 'password message')
    enc = lambda s: [al.idx(t) for t in text_tiles(s, B, MAP)]
    l1, l2, l4 = PASSWORD
    s1 = [0x26, 0x9C] + enc(l1) + [0x02, 0x46, 0x9C] + enc(l2) + [0x02, 0x67, 0x9C]
    s2 = [0x02, 0x86, 0x9C] + enc(l4) + [0x00]
    if len(s1) > 22 or len(s2) > 19:
        raise RuntimeError(f'password strings too long ({len(s1)}, {len(s2)})')
    # s1 must be exactly 22 bytes (the game copies 22, then the 8 password characters): pad line 1
    # with blank tiles (printed silently)
    n1 = 2 + len(enc(l1))
    s1 = s1[:n1] + [BLANK] * (22 - len(s1)) + s1[n1:]
    rom.put(0, 0x1897, bytes(s1))
    rom.put(0, 0x18AD, bytes(s2 + [0x00] * (19 - len(s2))))
    blk = bytearray(rom.get(BANK, 0x67AF, 4 + 77 * 16))
    for t, s in al.map.items():
        o = 4 + (s - 0xB3) * 16
        blk[o:o + 16] = t
    rom.put(BANK, 0x67AF, blk)
    return [f'password message: {len(al.map)}/28 tiles']


# ---------------------------------------------------------------- ending card (bank 11)
def patch_ending(rom, B):
    BANK = 11
    out = []
    for page, (blk_addr, table, ntiles, maxent) in enumerate(((0x6B00, 0x7579, 56, 16), (0x6E84, 0x75AB, 88, 26))):
        lines = ENDING[page]
        PITCH = 12
        H = 8 + PITCH * (len(lines) - 1)
        widths = [pixfont.render(l)[0] if l else 0 for l in lines]
        W = max(widths)
        cw = (W + 15) // 16; ch = (H + 15) // 16
        img = [[0] * (cw * 16) for _ in range(ch * 16)]
        for li, l in enumerate(lines):
            if not l:
                continue
            w, rows = pixfont.render(l)
            x0 = (cw * 16 - w) // 2; y0 = li * PITCH
            for y in range(8):
                for x in range(w):
                    img[y0 + y][x0 + x] = rows[y][x]
        # screen placement: centred
        tx0 = (20 - 2 * cw) // 2; ty0 = (18 - 2 * ch) // 2
        cells = []
        for cy in range(ch):
            for cx in range(cw):
                sub = [[img[cy * 16 + y][cx * 16 + x] for x in range(16)] for y in range(16)]
                if any(any(r) for r in sub):
                    cells.append((cx, cy, sub))
        if 4 * len(cells) > ntiles or len(cells) > maxent:
            raise RuntimeError(f'ending page {page + 1}: {len(cells)} cells too many')
        MAP = {0: 0, 1: 1}
        data = bytearray(rom.get(BANK, blk_addr + 4, ntiles * 16))
        tab = bytearray()
        for k, (cx, cy, sub) in enumerate(cells):
            b = 0x80 + 4 * k
            quads = [(0, 0), (0, 8), (8, 0), (8, 8)]          # b: TL, b+1: BL, b+2: TR, b+3: BR
            for q, (ox, oy) in enumerate(quads):
                px = [[sub[oy + y][ox + x] for x in range(8)] for y in range(8)]
                data[(4 * k + q) * 16:(4 * k + q + 1) * 16] = B.tile_bytes(px, MAP)
            addr = 0x9800 + (ty0 + 2 * cy) * 32 + tx0 + 2 * cx
            tab += bytes([b, addr & 0xFF, addr >> 8])
        for k in range(len(cells), ntiles // 4):
            data[k * 64:(k + 1) * 64] = bytes(64)
        tab += b'\xff\xff'
        old_end = table
        while rom.get(BANK, old_end, 2) != b'\xff\xff':
            old_end += 3
        if len(tab) > old_end + 2 - table:
            raise RuntimeError('ending table too long')
        rom.put(BANK, blk_addr + 4, data)
        rom.put(BANK, table, tab)
        out.append(f'ending page {page + 1}: {len(cells)} cells')
    return out


# ---------------------------------------------------------------- Yamato battle HUD weapon label
def patch_battle(rom, space, tramp, B):
    BANK = 3
    BLOCK = 0x62BF                    # battle tile set, dest $9000 (tiles $00-$79, signed addressing)
    GRID = 0x6A63                     # window layout, 7 rows x 32
    SLOTS = [0x19, 0x1A, 0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x6B, 0x75]
    MAP = {0: 3, 1: 2}                # label: ink colour 2 on colour 3 (like the original kana)
    BL = 0x7D                         # blank label cell (all colour 3)
    assert rom.get(BANK, BLOCK, 4) == bytes([0x00, 0x90, 0xA0, 0x07])
    blank = B.tile_bytes([[0] * 8 for _ in range(8)], MAP)
    def enc(text):
        ts = text_tiles(text, B, MAP, width_tiles=len(SLOTS))
        cells, data = [], {}
        k = 0
        for t in ts:
            if t == blank:
                cells.append(BL); continue
            cells.append(SLOTS[k]); data[SLOTS[k]] = t; k += 1
        while cells and cells[-1] == BL:
            cells.pop()
        return (cells + [BL] * 11)[:11], data
    c0, d0 = enc(BATTLE_WEAPON)
    c4, d4 = enc(BATTLE_FIRE)
    # free tile $75: the window layout used it as blank filler (identical to $63)
    g = bytearray(rom.get(BANK, GRID, 2 + 7 * 32))
    assert g[:2] == bytes([7, 32])
    for i in range(2, len(g)):
        if g[i] == 0x75:
            g[i] = 0x63
    lab = 2 + 4 * 32 + 5
    assert g[lab - 1] == 0x6A
    g[lab:lab + 11] = bytes(c0)
    rom.put(BANK, GRID, g)
    # default tiles in the battle tile set = weapon label
    blk = bytearray(rom.get(BANK, BLOCK, 4 + 0x7A0))
    for sl, t in d0.items():
        blk[4 + sl * 16:4 + sl * 16 + 16] = t
    rom.put(BANK, BLOCK, blk)
    # label strings
    assert rom.get(0, 0x2D64, 2) == bytes([0x6E, 0x2D])
    rom.put(0, 0x2D6E, bytes(c0))
    rom.put(0, 0x2D9A, bytes(c4))
    # per-entry tile blocks (slot runs: $19-$1F, $6B, $75)
    def blocks(data):
        out = []
        for run in ((0x19, 7), (0x6B, 1), (0x75, 1)):
            st, n = run
            payload = b''.join(data.get(st + i, blank) for i in range(n))
            d = 0x9000 + st * 16
            bb, ba = B.alloc_any(space, 4 + len(payload))
            rom.put(bb, ba, bytes([d & 0xFF, d >> 8, len(payload) & 0xFF, len(payload) >> 8]) + payload)
            out.append((bb, ba))
        return out
    b0, b4 = blocks(d0), blocks(d4)
    def loader(bl):
        c = []
        for bb, ba in bl:
            c += [0x3E, bb, 0xF5, 0x11, ba & 0xFF, ba >> 8] + tramp.switch_from_stack() \
                 + [0xCD, 0x9F, 0x03] + tramp.restore()
        return c
    # skip the load when the right label is already in VRAM (this routine runs every frame for the blinking):
    # compare one byte of tile $19 that differs between the two labels
    t19a, t19b = d0.get(0x19, blank), d4.get(0x19, blank)
    k = next(i for i in range(16) if t19a[i] != t19b[i])
    vaddr = 0x9190 + k
    def guarded(bl, want):
        body = loader(bl)
        # wait for VRAM access (STAT mode 0/1), read, compare; skip loader if equal
        chk = [0xF0, 0x41, 0xE6, 0x02, 0x20, 0xFA,              # ldh a,($41) ; and 2 ; jr nz,-6
               0xFA, vaddr & 0xFF, vaddr >> 8,                  # ld a,(vaddr)
               0xFE, want, 0x28, len(body)]                     # cp want ; jr z,skip
        return chk + body
    L0, L4 = guarded(b0, t19a[k]), guarded(b4, t19b[k])
    tail = [0xD1, 0x21, 0x85, 0x9C, 0x01, 0x0B, 0x00, 0xC3, 0x15, 0x03]    # pop de ; ld hl,$9C85 ; ld bc,11 ; jp $0315
    # push de ; ld a,e ; cp $6E ; jr nz,+L0+2 ; <L0> ; jr tail ; cp $9A ; jr nz,tail ; <L4> ; tail
    code = [0xD5, 0x7B, 0xFE, 0x6E, 0x20, len(L0) + 2] + L0 + [0x18, 0]
    jr_pos = len(code) - 1
    code += [0xFE, 0x9A, 0x20, len(L4)] + L4
    code[jr_pos] = len(code) - (jr_pos + 1)
    code += tail
    hook = tramp.place(code)
    assert rom.get(0, 0x2D5B, 9) == bytes([0x21, 0x85, 0x9C, 0x01, 0x0B, 0x00, 0xC3, 0x15, 0x03])
    rom.put(0, 0x2D5B, [0xC3, hook & 0xFF, hook >> 8])
    return [f'battle label: {len(d0)}/{len(SLOTS)} tiles, fire label {len(d4)}']
