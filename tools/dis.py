"""Minimal SM83 (Game Boy CPU) disassembler.
usage: dis.py rom.gb <bank> <cpu_addr_hex> <count>
"""
import sys

R = ['b', 'c', 'd', 'e', 'h', 'l', '(hl)', 'a']
RP = ['bc', 'de', 'hl', 'sp']
RP2 = ['bc', 'de', 'hl', 'af']
CC = ['nz', 'z', 'nc', 'c']
ALU = ['add a,', 'adc a,', 'sub ', 'sbc a,', 'and ', 'xor ', 'or ', 'cp ']
ROT = ['rlc', 'rrc', 'rl', 'rr', 'sla', 'sra', 'swap', 'srl']


def decode(m, pc):
    """m(addr)->byte. returns (length, text, target or None)"""
    op = m(pc)
    b1 = m(pc + 1); b2 = m(pc + 2)
    n16 = b1 | b2 << 8
    e8 = b1 - 256 if b1 > 127 else b1
    x, y, z = op >> 6, (op >> 3) & 7, op & 7
    p, q = y >> 1, y & 1
    if op == 0xCB:
        x2, y2, z2 = b1 >> 6, (b1 >> 3) & 7, b1 & 7
        if x2 == 0: return 2, f'{ROT[y2]} {R[z2]}', None
        return 2, f"{['', 'bit', 'res', 'set'][x2]} {y2},{R[z2]}", None
    if x == 0:
        if z == 0:
            if y == 0: return 1, 'nop', None
            if y == 1: return 3, f'ld (${n16:04X}),sp', None
            if y == 2: return 2, 'stop', None
            if y == 3: return 2, f'jr ${(pc + 2 + e8) & 0xFFFF:04X}', (pc + 2 + e8) & 0xFFFF
            return 2, f'jr {CC[y-4]},${(pc + 2 + e8) & 0xFFFF:04X}', (pc + 2 + e8) & 0xFFFF
        if z == 1:
            if q == 0: return 3, f'ld {RP[p]},${n16:04X}', None
            return 1, f'add hl,{RP[p]}', None
        if z == 2:
            t = ['ld (bc),a', 'ld a,(bc)', 'ld (de),a', 'ld a,(de)', 'ld (hl+),a', 'ld a,(hl+)', 'ld (hl-),a', 'ld a,(hl-)']
            return 1, t[y], None
        if z == 3: return 1, f"{'inc' if q == 0 else 'dec'} {RP[p]}", None
        if z == 4: return 1, f'inc {R[y]}', None
        if z == 5: return 1, f'dec {R[y]}', None
        if z == 6: return 2, f'ld {R[y]},${b1:02X}', None
        return 1, ['rlca', 'rrca', 'rla', 'rra', 'daa', 'cpl', 'scf', 'ccf'][y], None
    if x == 1:
        if op == 0x76: return 1, 'halt', None
        return 1, f'ld {R[y]},{R[z]}', None
    if x == 2: return 1, f'{ALU[y]}{R[z]}', None
    # x == 3
    if z == 0:
        if y < 4: return 1, f'ret {CC[y]}', None
        if y == 4: return 2, f'ldh ($FF{b1:02X}),a', None
        if y == 5: return 2, f'add sp,{e8}', None
        if y == 6: return 2, f'ldh a,($FF{b1:02X})', None
        return 2, f'ld hl,sp{e8:+d}', None
    if z == 1:
        if q == 0: return 1, f'pop {RP2[p]}', None
        return 1, ['ret', 'reti', 'jp (hl)', 'ld sp,hl'][p], None
    if z == 2:
        if y < 4: return 3, f'jp {CC[y]},${n16:04X}', n16
        return [(1, 'ld ($FF00+c),a', None), (3, f'ld (${n16:04X}),a', None), (1, 'ld a,($FF00+c)', None), (3, f'ld a,(${n16:04X})', None)][y - 4]
    if z == 3:
        if y == 0: return 3, f'jp ${n16:04X}', n16
        if y == 6: return 1, 'di', None
        if y == 7: return 1, 'ei', None
        return 1, f'db ${op:02X}', None
    if z == 4:
        if y < 4: return 3, f'call {CC[y]},${n16:04X}', n16
        return 1, f'db ${op:02X}', None
    if z == 5:
        if q == 0: return 1, f'push {RP2[p]}', None
        if p == 0: return 3, f'call ${n16:04X}', n16
        return 1, f'db ${op:02X}', None
    if z == 6: return 2, f'{ALU[y]}${b1:02X}', None
    return 1, f'rst ${y*8:02X}', y * 8


def mapper(rom, bank):
    def m(a):
        a &= 0xFFFF
        if a < 0x4000: return rom[a]
        if a < 0x8000: return rom[bank * 0x4000 + a - 0x4000]
        return 0
    return m


if __name__ == '__main__':
    rom = open(sys.argv[1], 'rb').read()
    bank = int(sys.argv[2]); pc = int(sys.argv[3], 16); n = int(sys.argv[4])
    m = mapper(rom, bank)
    for _ in range(n):
        ln, t, _ = decode(m, pc)
        raw = ' '.join(f'{m(pc+i):02x}' for i in range(ln))
        print(f'{bank:02X}:{pc:04X}  {raw:<9} {t}')
        pc += ln
