"""arm9 changes: room at the start of the heap, message buffer, word wrap, proportional letters, "!".  All addresses: notes/survey.md.

The heap arena starts at the end of the overlays (literal 0x020056ec = 0x022f9ea0) and all of it goes to one heap. apply() starts it later;
the room in front (EXTRA) is a third autoload section, filled by the start-up code: our code and the name dictionary first, then (zeroed) the message buffer and the buffer of tools/namedict.py."""
import struct
import keystone, ndspy.code
import msgfile, namedict, nameentry, genames, progstr
B = 0x02000000; EXTRA = 0x022f9ea0; ARENA = 0x020056ec
MSGBUF_OLD, MSGBUF_LEN, MSGBUF_REFS = 0x021a11e4, 0x6000, 11     # literals pointing at the buffer (24,576 bytes)
B0_SIZE = 0x02062ae4                          # literal 0x2e19 = size of block 0
HALF_FONT, HALF_LIST = 0x020eabd0, 0x02142534 # 24 bytes per glyph; list of 288 characters
LOOP = 0x02084aa8; EDGE, LEFT = 0x0213b924, 0x021ebeb4
al = progstr.al
def u32(a, at): return struct.unpack_from('<I', a, at - B)[0]
def w32(a, at, old, new):
    assert u32(a, at) == old, f'{at:08x}: {u32(a, at):08x}, expected {old:08x}'
    struct.pack_into('<I', a, at - B, new)
def asm(src, at):
    b = bytes(keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM).asm(src, at)[0])
    # keystone leaves a conditional bl to a later label as a branch to itself
    assert not any(b[i:i + 3] == b'\xfe\xff\xff' and b[i + 3] & 0xe == 0xa for i in range(0, len(b), 4)), 'branch to itself'; return b
# Text drawer, top of its loop (r0 = character, r7 -> it, r8 -> pen x; r1 = 1 right after an automatic break, must survive). The game breaks a line only
# when the pen is past the edge; here a space becomes a line break when the word after it would end past the edge, or when a line was just broken (the game drops that one).
# Some boxes set the left edge only and leave the right one at 256 (the screen): a left margin of up to 32 px is then used on the right as well. ASCII has the width table, other single bytes are 6 px, full-width 12 px.
# Proportional letters: the second routine (advance) replaces the fixed 6 px.
# Digits keep 6 px (columns of numbers), a space is SPACE px between words and 6 px next to another space or a digit (padding of numbers).
SPACE = namedict.SPACE
WRAP = f'''
    cmp r0, #{namedict.TAB}
    beq tab
    cmp r0, #0x20
    bne out
    cmp r1, #0
    movne r0, #0xa
    bne out
    push {{r4, r5}}
    ldr ip, [r8]
    add ip, ip, #{SPACE}
    adr r4, table
    add r2, r7, #1
next:
    ldrb r3, [r2], #1
    cmp r3, #0x20
    bls end
    cmp r3, #0x80
    ldrblo r5, [r4, r3]
    addlo ip, ip, r5
    blo next
    cmp r3, #0x9f
    bls double
    cmp r3, #0xe0
    addlo ip, ip, #6
    blo next
double:
    add ip, ip, #12
    ldrb r3, [r2], #1
    cmp r3, #0
    bne next
end:
    pop {{r4, r5}}
    ldr r3, edge
    ldr r3, [r3]
    cmp r3, #0xff                @ 255 or 256 = the screen
    blo test
    ldr r2, left
    ldr r2, [r2]
    cmp r2, #0x20
    subls r3, r3, r2
test:
    cmp ip, r3
    movgt r0, #0xa
out:
    cmp r0, #0xa
    bx lr
tab:
    ldrb r2, [r7, #1]!
    ldr r3, [r8]
    sub r2, r2, #0x20
    add r3, r3, r2
    str r3, [r8]
    b out
advance:
    ldrb r1, [r7]
    cmp r1, #0x20
    beq space
    cmp r1, #0x80
    adrlo r2, table
    ldrblo r1, [r2, r1]
    movhs r1, #6
    add r0, r0, r1
    bx lr
space:
    ldrb r2, [r7, #-1]
    ldrb r3, [r7, #1]
    mov r1, #{SPACE}
    cmp r2, #0x20
    cmpne r3, #0x20
    moveq r1, #6
    sub r3, r3, #0x30
    cmp r3, #9
    movls r1, #6
    add r0, r0, r1
    bx lr
edge:
    .word {EDGE}
left:
    .word {LEFT}
table:
'''
def wrap_src(): return '\n'.join(l.split('@')[0] for l in WRAP.split('\n'))
ADV = 0x02084cac; PIXELS = 0x020ea85c   # PIXELS: byte of the glyph for each of its 6 x 12 pixels
def prop_font(arm9):
    """Move every ASCII letter to the left edge of its cell -> 128 advances (ink with its shadow = 1 px between letters)."""
    f, l = HALF_FONT - B, HALF_LIST - B; w = bytearray([6]) * 128; w[0x20] = SPACE; idx = [u32(arm9, PIXELS + 4 * i) for i in range(72)]
    for c in range(0x21, 0x7f):
        n = arm9.find(bytes([c]), l, l + 288) - l
        if n < 0 or 0x30 <= c <= 0x39: continue
        g = arm9[f + 24 * n:f + 24 * n + 24]; px = [[g[idx[y * 6 + x]] >> (6 - 2 * (x & 3)) & 3 for x in range(6)] for y in range(12)]
        cols = [x for x in range(6) if any(r[x] for r in px)]
        if not cols: continue
        o = bytearray(24)
        for y in range(12):
            for x in range(cols[0], cols[-1] + 1): o[idx[y * 6 + x - cols[0]]] |= px[y][x] << (6 - 2 * (x - cols[0] & 3))
        arm9[f + 24 * n:f + 24 * n + 24] = o; w[c] = cols[-1] - cols[0] + 1
    return bytes(w)
def name_code(names, w, at, buf):
    """names = Names.pairs(): expander (first) + dictionary, at address at"""
    pairs, fam, giv, _ = names; import names as n
    d = namedict.build(pairs, fam, giv, n.NOT_ALONE, n.ALONE_OK, w); size = len(asm(namedict.source(buf, at, at), at))
    return asm(namedict.source(buf, at + size, EXTRA + len(asm(wrap_src(), EXTRA))), at) + namedict.pack(d), d
def prop_code(widths):
    """-> code for EXTRA with the table behind it, address of advance"""
    code = asm(wrap_src(), EXTRA); i = code.index(asm('ldrb r1, [r7]', EXTRA)); return code + widths, EXTRA + i
def widths(arm9):
    """128 advances, from the clean main code."""
    a = bytearray(arm9); glyph_bang(a); return prop_font(a)
def glyph_bang(arm9):
    # "!" is glyph 0, which the drawers take as "nothing": move it to the unused, empty glyph 281
    f, l = HALF_FONT - B, HALF_LIST - B; assert arm9[l] == 0x21 and arm9[l + 281] == 0xa5 and not any(arm9[f + 24 * 281:f + 24 * 282])
    arm9[f + 24 * 281:f + 24 * 282] = arm9[f:f + 24]; arm9[l + 281] = 0x21; arm9[l] = 0
    # ":" was two dots one pixel high and read as a dash: now the dot of "." twice
    dot, colon = (f + 24 * arm9.find(c, l, l + 288) - 24 * l for c in (b'.', b':')); assert arm9[colon:colon + 24].hex() == '0000000014002a0000000000000014002a00000000000000'
    arm9[colon:colon + 24] = arm9[dot:dot + 24]; arm9[colon + 8:colon + 14] = arm9[dot + 16:dot + 22]
STRLEN = 0x020855e4     # length in bytes; about 60 places multiply it by 6 to put something behind, in the middle or at the right: these get namedict's measure
def layout_sites(images):
    for t, (b, d) in images.items():
        for i in range(0, len(d) - 60, 4):
            w = struct.unpack_from('<I', d, i)[0]
            if w >> 24 != 0xeb or b + i + 8 + ((w & 0xffffff ^ 0x800000) - 0x800000) * 4 != STRLEN: continue
            six = mul = False
            for x in struct.unpack_from('<14I', d, i + 4):
                if x >> 24 & 15 == 11: break
                six |= x & 0x0fff0fff == 0x03a00006; mul |= x & 0x0fc000f0 == 0x90 and six
            if mul or b + i == 0x020ac638: yield t, b + i
def cell_sites(images):
    """Calls of strlen that centre a list cell: x = left edge + 2 + (N - length) * 3 (namedict `cell`); 0x020a265c = the rank column of genames.py."""
    for t, (b, d) in images.items():
        for i in range(0, len(d) - 60, 4):
            w, *x = struct.unpack_from('<5I', d, i)
            if w >> 24 == 0xeb and b + i + 8 + ((w & 0xffffff ^ 0x800000) - 0x800000) * 4 == STRLEN and 0xe3a00003 in x and any(y & 0xffffcf00 == 0xe2600000 for y in x[:2]) and b + i != 0x020a265c: yield t, b + i
# Battle, upper screen (overlay 13): the names of both sides were moved to the right with full-width spaces; English starts at a fixed x. Marks of the unit: Bld / Nin / Can side by side.
MOV = lambda reg, n: 0xe3a00000 | reg << 12 | n
BATTLE = [(0x022e1a30, MOV(2, 0x89), MOV(2, 0x8b)),      # grade behind the unit type ("Atake" 25 px from 0x71)
          (0x022e1a70, MOV(2, 0x95), MOV(2, 0x92)),      # formation (up to 25 px) in front of Bld at 0xad
          (0x022e1d48, MOV(0, 0x18), MOV(0, 0x24)),      # width cleared for the terrain name
          (0x022e22d0, 0xe2600010, MOV(0, 0)), (0x022e2340, MOV(2, 8), MOV(2, 14)), (0x022e23c8, 0xe260000c, MOV(0, 0)), (0x022e2430, MOV(2, 0xa6), MOV(2, 0xb8)),
          *((a, MOV(2, 0xb9), MOV(2, 0xbc)) for a in (0x022e1b00, 0x022e1b28, 0x022e1ce4)), *((a, MOV(2, 0xc5), MOV(2, 0xcb)) for a in (0x022e1b5c, 0x022e1b84, 0x022e1d08))]
# Development screen (overlay 15): the labels of the 8 plan buttons and OK stand at fixed x: (mov r0, #x), old x, middle of the button, text
DEVELOP = [(0x022bc120, 0x28, 50, 'Fields'), (0x022bc140, 0x61, 101, 'Town'), (0x022bc160, 0x8e, 152, 'Goods'), (0x022bc180, 0xc7, 203, 'Village'),
           (0x022bc1a0, 0x28, 50, 'Smithy'), (0x022bc1c0, 0x5b, 101, 'Market'), (0x022bc1e0, 0x8e, 152, 'Cancel'), (0x022bc200, 0xc1, 203, 'OK')]
# Unit set-up before a battle (overlay 0): labels end at 76, the name follows its label (a space in the string) or stands at 80
COUNCIL = [(0x02233e68, 0x2c, 'C-in-C'), (0x02233ed8, 0x38, 'Strat.'), (0x02233f40, 0x38, 'Deputy'), (0x02233ffc, 0x38, 'Rice')]
NAME_ENTRY = 0xa00      # room for tools/nameentry.py and genames.py
def apply(arm9, blocks, names, images, overlays, tl):
    """Patch the bytearray arm9 (decompressed main code) and overlays {tag: bytearray} in place -> the bytes for EXTRA, the size of the zeroed part behind them, counts.
    images = progstr.from_rom of the clean ROM, tl = progstr.load()."""
    glyph_bang(arm9)
    w = prop_font(arm9); code, adv = prop_code(w); w32(arm9, ADV, 0xe2800006, struct.unpack('<I', asm(f'bl {adv}', ADV))[0])
    at = EXTRA + len(code); n = len(name_code(names, w, at, 0)[0])
    strings, st = progstr.apply(images, arm9, overlays, tl, al(at + n)); buf = al(at + n) + len(strings) + NAME_ENTRY + 31 & ~31; size = msgfile.ram_size(blocks) - (len(msgfile.build_block(blocks[0])) + 3 & ~3) + 31 & ~31
    expand = al(MSGBUF_OLD + len(msgfile.build_block(blocks[0]))); assert expand + namedict.CAP <= MSGBUF_OLD + MSGBUF_LEN      # original message buffer: block 0, then the expanded string; buf: the current block
    code += name_code(names, w, at, expand)[0]; code += bytes(-len(code) % 4) + strings; code += bytes(-len(code) % 32)
    m = at + code[at - EXTRA:].index(asm('push {r1, r2, r3, ip, lr}', at)); sites = list(layout_sites(images)); st['layout sites'] = len(sites); assert len(sites) == 53, len(sites)
    for t, a in sites:
        img, base = (arm9, B) if t == 'A9' else (overlays[t], images[t][0]); assert img[a - base:a - base + 4] == images[t][1][a - base:a - base + 4]
        img[a - base:a - base + 4] = asm(f'bl {m}', a)
    first = asm('push {r1, lr}', at); assert code[at - EXTRA:].count(first) == 1; m = at + code[at - EXTRA:].index(first); sites = list(cell_sites(images)); st['list cells'] = len(sites)
    for t, a in sites:
        img, base = (arm9, B) if t == 'A9' else (overlays[t], images[t][0]); assert img[a - base:a - base + 4] == images[t][1][a - base:a - base + 4]
        img[a - base:a - base + 4] = asm(f'bl {m}', a)
    h = lambda first: at + code[at - EXTRA:].index(asm(first, at)); bio, height, newline = h('push {r0, r1, lr}'), h('push {r0, r3}'), h('push {r3, lr}')
    w32(arm9, 0x02084a9c, 0xe3a0900e, struct.unpack('<I', asm(f'bl {height}', 0x02084a9c))[0]); w32(arm9, 0x02084e48, 0xe280200e, struct.unpack('<I', asm(f'bl {newline}', 0x02084e48))[0])
    for a in (0x020af4c0, 0x020afe7c): w32(arm9, a, u32(images['A9'][1], a), struct.unpack('<I', asm(f'bl {bio}', a))[0])      # two pages with the same box: biography, views
    for a in (0x020af484, 0x020afe40): w32(arm9, a, MOV(1, 0x6f), MOV(1, namedict.BIO_Y)); w32(arm9, a + 8, MOV(3, 0x51), MOV(3, 0xc0 - namedict.BIO_Y))     # what is cleared before
    o, base = overlays['13'], images['13'][0]
    for a, old, new in BATTLE:
        assert struct.unpack_from('<I', o, a - base)[0] == old, hex(a); struct.pack_into('<I', o, a - base, new)
    o, base = overlays['14'], images['14'][0]; assert o[0x022a54a8 - base:][:4] == asm('bl 0x020b2adc', 0x022a54a8); o[0x022a54a8 - base:0x022a54ac - base] = asm(f'bl {h("push {r0, r1, r2, r3, ip, lr}")}', 0x022a54a8)
    o, base = overlays['15'], images['15'][0]
    for a, x, mid, t in DEVELOP:
        assert struct.unpack_from('<I', o, a - base)[0] == MOV(0, x), hex(a); struct.pack_into('<I', o, a - base, MOV(0, mid - sum(w[ord(c)] for c in t) // 2))
    o, base = overlays['00'], images['00'][0]
    for a, x, t in COUNCIL:
        assert struct.unpack_from('<I', o, a - base)[0] == MOV(0, x), hex(a); struct.pack_into('<I', o, a - base, MOV(0, 80 - SPACE - sum(w[ord(c)] for c in t)))
    code += nameentry.apply(asm, EXTRA + len(code), arm9, B, overlays['14'], images['14'][0]); code += bytes(-len(code) % 4); code += genames.apply(asm, EXTRA + len(code), arm9, B); assert EXTRA + len(code) <= buf; code += bytes(buf - EXTRA - len(code))
    # difficulty in the clan information: both words were copied to 5-byte fields, now used where they are
    w32(arm9, 0x020d0c60, 0xe28d2000, struct.unpack('<I', asm('ldr r2, [pc, #0x198]', 0))[0]); w32(arm9, 0x020d0c64, 0xe28d1005, struct.unpack('<I', asm('ldr r1, [pc, #0x198]', 0))[0])
    w32(arm9, namedict.DRAWER, 0xe92d4ff0, struct.unpack('<I', asm(f'b {at}', namedict.DRAWER))[0])
    w32(arm9, LOOP, 0xe350000a, struct.unpack('<I', asm(f'bl {EXTRA}', LOOP))[0])
    # the read position 0x021a11c0 (32 bits) got only its low half at the start of a message, the high half was always 0 as long as both blocks were within 64 KB: now the whole word is written
    for i, o, t in ((0x0205fd34, 0xe5c21000, 'orr r1, r1, r0, lsl #8'), (0x0205fd38, 0xe5c20001, 'str r1, [r2]'), (0x0205fe00, 0xe5921000, 'ldrh r1, [r2]')): w32(arm9, i, o, struct.unpack('<I', asm(t, i))[0])
    n = 0
    for i in range(0, 0x140000, 4):
        n += struct.unpack_from('<I', arm9, i)[0] == MSGBUF_OLD
    assert n == MSGBUF_REFS, n
    w32(arm9, B0_SIZE, 0x2e19, buf - MSGBUF_OLD)      # only used as the distance from block 0 to the current block (0x0205fd88, 0x0205fee4)
    w32(arm9, ARENA, EXTRA, buf + size)
    return code, size, st
def put(rom, arm9, extra, overlays):
    """Write arm9 back with the EXTRA section, and the overlays."""
    for n, o in rom.loadArm9Overlays().items():
        new = overlays[f'{n:02}']; assert len(new) == len(o.data) and not o.compressed
        if new != o.data: rom.files[o.fileID] = bytes(new)
    m = rom.loadArm9(); assert len(m.sections) == 3 and len(m.sections[0].data) <= len(arm9)
    m.sections[0].data = arm9[:len(m.sections[0].data)]
    m.sections.append(ndspy.code.MainCodeFile.Section(extra[0], EXTRA, extra[1])); rom.arm9 = m.save()
