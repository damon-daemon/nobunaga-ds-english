"""Runs the text hooks (patch.WRAP: word wrap and advance) on their own. Needs unicorn: .venv/bin/python tools/hooktest.py"""
import os, struct, sys
try: from unicorn import *; from unicorn.arm_const import *
except ImportError: sys.exit('unicorn is not installed: hooks not tested')
import patch
a = bytearray(open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/work/arm9.bin', 'rb').read())
patch.glyph_bang(a); W = patch.prop_font(a); CODE, ADV = patch.prop_code(W); SP = patch.SPACE
def run(start, text, at, x, left, right, r0, r1=0):
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM); u.mem_map(0x02000000, 0x400000); u.mem_write(patch.EXTRA, CODE)
    u.mem_write(0x02010000, text + b'\0'); u.mem_write(0x02011000, struct.pack('<I', x)); u.mem_write(patch.EDGE, struct.pack('<I', right)); u.mem_write(patch.LEFT, struct.pack('<I', left))
    for r, v in ((UC_ARM_REG_R0, r0), (UC_ARM_REG_R1, r1), (UC_ARM_REG_R4, 44), (UC_ARM_REG_R5, 55), (UC_ARM_REG_R7, 0x02010000 + at), (UC_ARM_REG_R8, 0x02011000), (UC_ARM_REG_SP, 0x02020000), (UC_ARM_REG_LR, 0x02030000)): u.reg_write(r, v)
    u.emu_start(start, 0x02030000, count=100000); assert u.reg_read(UC_ARM_REG_PC) == 0x02030000, 'does not end'
    assert [u.reg_read(r) for r in (UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_SP)] == [44, 55, 0x02020000]
    return u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1)
def wrap(text, x, left, right, r1=0):
    r = run(patch.EXTRA, text, 0, x, left, right, text[0], r1); assert r[1] == r1; return r[0] == 10
wd = lambda s: sum(W[c] for c in s); T = []
# each word: just fits, one pixel too much; box edges: explicit, screen with small left margin (mirrored), screen with a stale one, whole screen
for word, px in ((b'abc', wd(b'abc')), (b'illicit', wd(b'illicit')), (b'\x8e\x4f\x8c\xcb', 24), (b'\x83\x41x', 12 + wd(b'x')), (b'\xb1\xb2', 12)):
    for left, right, edge in ((20, 236, 236), (20, 256, 236), (228, 256, 256), (0, 256, 256), (0, 200, 200)):
        for tail in (b'', b' zz'): T += [(wrap(b' ' + word + tail, edge - SP - px + d, left, right), bool(d)) for d in (0, 1)]
T += [(wrap(b'abc', 250, 0, 256), False), (wrap(b'\nabc', 5, 0, 256), True), (wrap(b' abc', 20, 20, 236, 1), True)]
for t, at, e in ((b'a b', 1, SP), (b'a  b', 1, 6), (b'a  b', 2, 6), (b'a 5', 1, 6), (b'i', 0, W[105]), (b'5', 0, 6), (b'\xb1', 0, 6)): T.append((run(ADV, t, at, 0, 0, 256, 100)[0], 100 + e))
T.append((run(patch.EXTRA, b'\x1f\x2aab', 0, 9, 0, 256, 0x1f)[0], 0x1f))
# name expander against its model: every name, then random mixes of names, columns, escapes and plain text
import random, names, namedict
P = names.from_work().pairs(); AT, BUF = 0x02040000, 0x02300000; NC, D = patch.name_code(P, W, AT, BUF)
u = Uc(UC_ARCH_ARM, UC_MODE_ARM); u.mem_map(0x02000000, 0x400000); u.mem_write(patch.EXTRA, CODE); u.mem_write(AT, NC); START = AT + patch.asm(namedict.source(BUF, 0x02000000, 0x02000000), AT).index(patch.asm('push {r4, r5, r6, r7, r8, sb, sl, lr}', AT))
def expand(t):
    u.mem_write(0x02010000, t + b'\0'); u.reg_write(UC_ARM_REG_R0, 0x02010000); u.reg_write(UC_ARM_REG_SP, 0x02020000); u.reg_write(UC_ARM_REG_LR, 0x02030000)
    u.emu_start(START, 0x02030000, count=300000); assert u.reg_read(UC_ARM_REG_PC) == 0x02030000, ('does not end', t)
    assert u.reg_read(UC_ARM_REG_SP) == 0x02020000; return bytes(u.mem_read(BUF, 1024)).split(b'\0')[0]
keys = [j.encode('cp932') for j in P[0]]; rnd = random.Random(1); bits = [b' ', b'  ', b'     ', b'\n', b'abc', b'Lord ', b' 12', b'\x1bC7', b'\x1b=!!', b'\x1bH', b'\x8f\xe9', b'\xb1', b'.']
for k in keys + [b''.join(rnd.choice(keys if rnd.random() < .5 else bits) for _ in range(rnd.randrange(1, 60))) for _ in range(3000)]: T.append((expand(k), D.expand(k)))
# width of a string in units of 6 px (namedict measure), against the model
MEASURE = AT + NC.index(patch.asm('push {r1, r2, r3, ip, lr}', AT))
def measure(t):
    u.mem_write(0x02010000, t + b'\0'); u.reg_write(UC_ARM_REG_R0, 0x02010000); u.reg_write(UC_ARM_REG_SP, 0x02020000); u.reg_write(UC_ARM_REG_LR, 0x02030000); u.reg_write(UC_ARM_REG_R1, 11); u.reg_write(UC_ARM_REG_R2, 22)
    u.emu_start(MEASURE, 0x02030000, count=300000); assert [u.reg_read(r) for r in (UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_R1, UC_ARM_REG_R2)] == [0x02030000, 0x02020000, 11, 22]; return u.reg_read(UC_ARM_REG_R0)
def model(t):
    o, i, n = D.expand(t), 0, 0
    while i < len(o):
        c = o[i]
        if c == 0x1b: i += 3
        elif c == namedict.TAB: n += o[i + 1] - 0x20; i += 2
        else: n += W[c] if c < 0x80 else 6; i += 1
    return (n + 5) // 6
for k in keys + [b'', b'\x1bC4Goal', b'Map Off', b'a  \x8e\x4f   b'] + [b''.join(rnd.choice(keys if rnd.random() < .5 else bits[:7] + bits[7:8]) for _ in range(rnd.randrange(1, 9))) for _ in range(500)]: T.append((measure(k), model(k)))
print(len(NC), 'bytes of code and names')
bad = [i for i, t in enumerate(T) if t[0] != t[1]]; print(len(T) - len(bad), 'of', len(T), 'hook cases right', bad); sys.exit(bool(bad))
