"""Minimal VCDIFF (RFC 3284) encoder/decoder, compatible with xdelta3.
usage: vcdiff.py make  original.gb patched.gb out.xdelta
       vcdiff.py apply original.gb patch.xdelta out.gb
Encoder: one window, source = whole original file, default code table, no secondary compression.
"""
import sys


def varint(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append(0x80 | (n & 0x7F))
        n >>= 7
    return bytes(reversed(out))


def read_varint(b, p):
    n = 0
    while True:
        c = b[p]; p += 1
        n = (n << 7) | (c & 0x7F)
        if not c & 0x80:
            return n, p


def make(src, tgt):
    ops = []                      # ('copy', addr, n) | ('add', bytes) | ('run', byte, n)
    i, N = 0, len(tgt)
    lit = bytearray()

    def flush():
        if lit:
            ops.append(('add', bytes(lit))); lit.clear()
    while i < N:
        # same-offset copy from source
        j = i
        while j < N and j < len(src) and tgt[j] == src[j]:
            j += 1
        if j - i >= 8:
            flush(); ops.append(('copy', i, j - i)); i = j; continue
        # run of one byte
        j = i
        while j < N and tgt[j] == tgt[i]:
            j += 1
        if j - i >= 16:
            flush(); ops.append(('run', tgt[i], j - i)); i = j; continue
        lit.append(tgt[i]); i += 1
    flush()
    data, inst, addr = bytearray(), bytearray(), bytearray()
    for op in ops:
        if op[0] == 'add':
            inst += bytes([1]) + varint(len(op[1])); data += op[1]
        elif op[0] == 'run':
            inst += bytes([0]) + varint(op[2]); data.append(op[1])
        else:
            inst += bytes([19]) + varint(op[2]); addr += varint(op[1])   # COPY size 0, mode 0 (VCD_SELF)
    body = bytes([0]) + varint(len(data)) + varint(len(inst)) + varint(len(addr)) + data + inst + addr
    tl = varint(N)
    delta = tl + body                                   # target window length, Delta_Indicator, lengths, sections
    win = bytes([0x01]) + varint(len(src)) + varint(0) + varint(len(delta)) + delta
    return bytes([0xD6, 0xC3, 0xC4, 0x00, 0x00]) + win


def apply(src, patch):
    b = patch
    assert b[:4] == bytes([0xD6, 0xC3, 0xC4, 0x00]), 'not a VCDIFF file'
    hi = b[4]; p = 5
    assert hi == 0, 'unsupported header (secondary compression / custom code table)'
    out = bytearray()
    while p < len(b):
        wi = b[p]; p += 1
        assert wi & 0x01 and not wi & 0x02, 'only source windows supported'
        slen, p = read_varint(b, p)
        spos, p = read_varint(b, p)
        _, p = read_varint(b, p)                          # length of delta encoding
        tlen, p = read_varint(b, p)
        assert b[p] == 0; p += 1
        dl, p = read_varint(b, p); il, p = read_varint(b, p); al, p = read_varint(b, p)
        if wi & 0x04:
            p += 4                                        # xdelta3 adler32
        data = b[p:p + dl]; p += dl
        ins = b[p:p + il]; p += il
        adr = b[p:p + al]; p += al
        seg = src[spos:spos + slen]
        t = bytearray(); dp = ip = ap = 0
        while ip < len(ins):
            code = ins[ip]; ip += 1
            n, ip = read_varint(ins, ip)
            if code == 0:
                t += bytes([data[dp]]) * n; dp += 1
            elif code == 1:
                t += data[dp:dp + n]; dp += n
            elif code == 19:
                a, ap = read_varint(adr, ap)
                for k in range(n):
                    x = a + k
                    t.append(seg[x] if x < slen else t[x - slen])
            else:
                raise ValueError(f'unsupported instruction {code}')
        assert len(t) == tlen
        out += t
    return bytes(out)


if __name__ == '__main__':
    cmd, a, b, c = sys.argv[1:5]
    if cmd == 'make':
        open(c, 'wb').write(make(open(a, 'rb').read(), open(b, 'rb').read()))
    else:
        open(c, 'wb').write(apply(open(a, 'rb').read(), open(b, 'rb').read()))
