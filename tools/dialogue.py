"""Story dialogue: word-wrap, pre-draw and encode every message, plus the printer hook.

Printer ($19D8, bank 0): maps bank $01 and reads the message table at $4559. We point it at bank $11 / $4000
where every message (including the opening ones) is re-encoded. At message start ($19ED, 'ld de,$C8E8')
a hook looks the message up in a table in bank $10 and, if present, clears the message's text area and
loads its pre-drawn tile block (from banks $12+) into the tile range the scene's original font used.
"""
import re
import pixfont

MARGIN = 1          # blank pixel column at the left of each line
PAGE_WAIT = 0xB4    # frames to wait before clearing for the next page (~3 s)
BLANK_TILE = 0x7C   # blank, and printed without the typing sound


def r16(rom, bank, a):
    return rom.r16(bank, a)


def parse_original(rom, m):
    """-> dict(prefix=bytes up to first glyph, cursor=addr of first glyph, suffix=trailing pause codes)."""
    p = rom.r16(1, 0x4559 + 2 * m)
    d = rom.get(1, p, 400)
    i = 2; cursor = d[0] | d[1] << 8
    prefix_end = None
    while True:
        c = d[i]
        if c == 0:
            break
        if c == 1:
            cursor = d[i + 6] | d[i + 7] << 8; i += 8; continue
        if c == 2:
            cursor = d[i + 1] | d[i + 2] << 8; i += 3; continue
        if c == 6:
            i += 2; continue
        prefix_end = i
        break
    if prefix_end is None:
        prefix_end = i
    # suffix: pause codes right before the terminator, after the last glyph
    j = 2; last_glyph_end = None; k = 2
    while True:
        c = d[k]
        if c == 0:
            end = k; break
        if c == 1: k += 8; continue
        if c == 2: k += 3; continue
        if c == 6: k += 2; continue
        k += 1; last_glyph_end = k
    suffix = bytes(d[last_glyph_end:end]) if last_glyph_end else b''
    if not all(suffix[x] == 6 for x in range(0, len(suffix), 2)):
        suffix = b''
    first_cursor = cursor
    return dict(prefix=bytes(d[:prefix_end]), cursor=first_cursor, suffix=suffix)


def width_px(text):
    return pixfont.render(text)[0] if text else 0


def vis_width(t):
    n = t.count('{N}')
    return width_px(re.sub(r'\{w:\d+\}|\{N\}', '', t)) + 26 * n


def wrap(paragraph, maxw):
    words = paragraph.split(' ')
    lines = []; cur = ''
    for w in words:
        t = (cur + ' ' + w) if cur else w
        if vis_width(t) + MARGIN <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
            if vis_width(cur) + MARGIN > maxw:
                raise ValueError(f'word too wide: {w}')
    lines.append(cur)
    return lines


def layout(text, maxw, maxlines):
    """-> list of pages, each a list of lines (strings, may contain {w:NN})."""
    pages = []
    for ptext in text.split('|'):
        lines = []
        for para in ptext.split('\n'):
            lines += wrap(para, maxw) if para else ['']
        while len(lines) > maxlines:
            pages.append(lines[:maxlines]); lines = lines[maxlines:]
        pages.append(lines)
    return pages


def render_line(line, mapping, tile_bytes):
    """-> list of ('tile', bytes) / ('wait', n) / ('num', code) items in print order."""
    # split on wait markers and {N}
    parts = re.split(r'(\{w:\d+\}|\{N\})', line)
    items = []
    # render the whole visible text continuously, but {N} breaks it into separate tile runs
    runs = []; cur = ''; waits = []
    for p in parts:
        if p.startswith('{w:'):
            waits.append((len(runs), len(cur), int(p[3:-1])))
        elif p == '{N}':
            runs.append(cur); cur = ''
            runs.append(None)
        else:
            cur += p
    runs.append(cur)
    first = True
    for ri, run in enumerate(runs):
        if run is None:
            items += [('num', 3), ('num', 4), ('num', 5)]
            continue
        if run == '' and not any(w[0] == ri for w in waits):
            continue
        lead = MARGIN if first else 0
        first = False
        w, rows = pixfont.render(run) if run else (0, [[0]] * 8)
        nt = max(1, (lead + w + 7) // 8)
        img = [[0] * (nt * 8) for _ in range(8)]
        for y in range(8):
            for x in range(w):
                img[y][lead + x] = rows[y][x]
        run_waits = [wt for wt in waits if wt[0] == ri]
        wait_after = {}
        for _, ci, n in run_waits:
            px = lead + (width_px(run[:ci]) if ci else 0)
            wait_after[max(0, (px - 1) // 8)] = n
        for t in range(nt):
            px = [[img[y][t * 8 + x] for x in range(8)] for y in range(8)]
            items.append(('tile', tile_bytes(px, mapping)))
            if t in wait_after:
                items.append(('wait', wait_after[t]))
    return items


def encode_message(text, prefix, cursor, suffix, first_tile, last_tile, mapping, tile_bytes, name):
    col = cursor & 0x1F; row = ((cursor - 0x9C00) >> 5) if cursor >= 0x9C00 else None
    maxw = (20 - col) * 8
    maxlines = 6 - row if row is not None else 4
    pages = layout(text, maxw, maxlines)
    blank = tile_bytes([[0] * 8 for _ in range(8)], mapping)
    uniq = {}
    out = bytearray(prefix)
    for pi, page in enumerate(pages):
        if pi:
            out += bytes([0x06, PAGE_WAIT, 0x01, cursor & 0xFF, cursor >> 8, 0x14, 0x06, BLANK_TILE,
                          cursor & 0xFF, cursor >> 8])
        for li, line in enumerate(page):
            if not line:
                continue
            addr = cursor + 0x20 * li
            if li > 0:          # line 0 of a page: cursor already set by the prefix / page clear
                out += bytes([0x02, addr & 0xFF, addr >> 8])
            items = render_line(line, mapping, tile_bytes)
            # drop trailing blank tiles
            while items and items[-1][0] == 'tile' and items[-1][1] == blank:
                items.pop()
            for kind, v in items:
                if kind == 'tile':
                    if v == blank:
                        out.append(BLANK_TILE); continue
                    if v not in uniq:
                        uniq[v] = first_tile + len(uniq)
                    out.append(uniq[v])
                elif kind == 'wait':
                    out += bytes([0x06, v])
                else:
                    out.append(v)
    out += suffix + b'\x00'
    n = len(uniq); cap = last_tile - first_tile + 1
    if n > cap:
        raise RuntimeError(f'{name}: {n} tiles > {cap} available ({first_tile:02X}-{last_tile:02X})')
    data = b''.join(sorted(uniq, key=lambda t: uniq[t]))
    return bytes(out), data, n, cap, pages


def tile_range(rom, m):
    if m in (0, 1, 2, 3, 69):
        return 0xC7, 0xF5       # warp stage font (bank 4 $5EE6 -> $8C70, 47 tiles)
    if m == 49:
        return 0xAA, 0xF5       # days screen: bank 13 font at $AA-$FF, digits at $F6-$FF
    fi = rom.get(1, 0x5292 + m - 4, 1)[0]
    p = rom.r16(1, 0x527A + 2 * fi)
    dest = rom.r16(1, p)
    return (dest - 0x8000) // 16, 0xFF
