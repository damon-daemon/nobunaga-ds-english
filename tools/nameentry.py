"""Letters in the name entry of the officer / treasure editor (overlay 14). Called by patch.apply; notes/survey.md "Name entry".
A name is an array of cells (u16, high byte first): officers 4 + 4 (022e4304; cursors +76 family, +78 given; +7a = field), treasures 6 (022e41e0; cursor +2e). Here a cell takes one kana / kanji or TWO letters:
8 letters per officer name, 12 per treasure, the records (8 / 12 bytes) stay the same. The first tab (it was: a kana, then the kanji with that reading) shows the letters itself and types them.
Letters are always put behind the last one, delete takes the last one; each cell is drawn where the one before it ended."""
import struct
KEYS = [chr(65 + i) for i in range(26)] + [chr(97 + i) for i in range(26)] + ["'", '-', ' ']      # 5 rows of 11
TABLE, REDRAW, DELETE, OFF, TRE, GRID, PEN = 0x022e12bc, 0x022ada04, 0x022affa4, 0x022e4304, 0x022e41e0, 0x022e4288, 0x021ebebc
STRCAT = 0x02012618
SRC = f'''
type_o:
    push {{r4, r5, r6, lr}}
    bl officer
    bl type
    cmp r0, #0
    beq done_o
    ldr r1, =0x{OFF:x}
    mov r0, #1
    strh r0, [r1, #0x7a]
done_o:
    pop {{r4, r5, r6, pc}}
type_t:
    push {{r4, r5, r6, lr}}
    bl treasure
    bl type
    pop {{r4, r5, r6, pc}}
officer:
    ldr r4, =0x{OFF:x}
    mov r6, #4
    ldrh r0, [r4, #0x7a]
    cmp r0, #0
    addeq r5, r4, #0x76
    addne r5, r4, #0x78
    addne r4, r4, #8
    bx lr
treasure:
    ldr r4, =0x{TRE:x}
    mov r6, #6
    add r5, r4, #0x2e
    bx lr
type:
    ldr r1, =0x{GRID:x}
    ldrh r2, [r1, #0x74]
    add r2, r1, r2, lsl #1
    ldrh r2, [r2]
    mov r3, #0
find:
    add ip, r4, r3, lsl #1
    ldrh r0, [ip]
    cmp r0, #0
    beq empty
    tst r0, #0x8000
    bne more
    tst r0, #0xff
    beq half
more:
    add r3, r3, #1
    cmp r3, r6
    blo find
    b end
half:
    tst r2, #0x8000
    orreq r0, r0, r2, lsr #8
    orrne r0, r0, #0x20
    strh r0, [ip]
    add r3, r3, #1
    beq end
    cmp r3, r6
    bhs end
    add ip, ip, #2
empty:
    strh r2, [ip]
    tst r2, #0x8000
    addne r3, r3, #1
end:
    cmp r3, r6
    mov r0, #0
    movhs r0, #1
    subhs r3, r6, #1
    strh r3, [r5]
    bx lr
delete:
    push {{r0, r4, r5, r6, lr}}
    cmp r0, #0
    bne del_t
    bl officer
    b del
del_t:
    bl treasure
del:
    subs r6, r6, #1
    bmi game
    add ip, r4, r6, lsl #1
    ldrh r0, [ip]
    cmp r0, #0
    beq del
    tst r0, #0x8000
    bne game
    strh r6, [r5]
    ands r1, r0, #0xff
    bicne r0, r0, #0xff
    bne put
    cmp r6, #0
    beq game
    mov r0, #0
put:
    strh r0, [ip]
    pop {{r0, r4, r5, r6, lr}}
    ldr ip, =0x{REDRAW:x}
    bx ip
game:
    pop {{r0, r4, r5, r6, lr}}
    stmdb sp!, {{lr}}
    ldr ip, =0x{DELETE + 4:x}
    bx ip
penx:
    cmp sl, #0
    moveq r0, sb
    ldrne r0, =0x{PEN:x}
    ldrne r0, [r0]
    bx lr
pen_f:
    cmp r5, #0
    moveq r0, fp
    ldrne r0, =0x{PEN:x}
    ldrne r0, [r0]
    bx lr
pen_c:
    cmp r8, #0
    moveq r0, r6
    ldrne r0, =0x{PEN:x}
    ldrne r0, [r0]
    bx lr
pen_4:
    ldr r4, =0x{PEN:x}
    ldr r4, [r4]
    bx lr
pen_g:
    add r0, r5, r6
    cmp r0, #0
    moveq r0, r4
    bxeq lr
    ldr r0, =0x{PEN:x}
    ldr r0, [r0]
    ldrb ip, [sp, #0x10]
    cmp r6, #0
    bxne lr
    cmp ip, #0x80
    addlo r0, r0, #4
    bx lr
full:
    ldrb r2, [r1]
    sub r2, r2, #0x21
    cmp r2, #0x5e
    ldrblo r2, [r0]
    sublo r2, r2, #0x21
    cmplo r2, #0x5e
    bhs join
    mov r2, #0
len1:
    ldrb r3, [r0, r2]
    cmp r3, #0
    addne r2, r2, #1
    bne len1
    add ip, r0, r2
    ldrb r3, [ip, #-1]
    cmp r3, #0x20
    beq join
    mov r3, r1
len2:
    ldrb lr, [r3], #1
    cmp lr, #0
    addne r2, r2, #1
    bne len2
    cmp r2, #15
    movls r3, #0x20
    strbls r3, [ip], #1
    movls r3, #0
    strbls r3, [ip]
join:
    ldr lr, =0x0203c2c8
    ldr ip, =0x{STRCAT:x}
    bx ip
file:
    push {{r4, r5, r6, lr}}
    ldr r5, [sp, #0x10]
    mov r4, #0
    strb r4, [r1]
    strb r4, [r2]
    str r4, [r3]
    str r4, [r5]
name:
    ldrb r4, [r0], #1
    cmp r4, #0
    beq done_f
    cmp r4, #0x3f
    beq years
    sub ip, r4, #0x30
    cmp ip, #9
    bls years
    strb r4, [r2], #1
    mov ip, #0
    strb ip, [r2]
    b name
years:
    cmp r4, #0x2d
    moveq r3, r5
    sub ip, r4, #0x30
    cmp ip, #9
    ldrls r6, [r3]
    addls r6, r6, r6, lsl #2
    addls r6, ip, r6, lsl #1
    strls r6, [r3]
    ldrb r4, [r0], #1
    cmp r4, #0
    bne years
done_f:
    pop {{r4, r5, r6, pc}}
'''
LABELS = {'type_o': 'push {r4, r5, r6, lr}', 'delete': 'push {r0, r4, r5, r6, lr}', 'penx': 'cmp sl, #0', 'full': 'ldrb r2, [r1]', 'file': 'ldr r5, [sp, #0x10]', 'pen_f': 'cmp r5, #0', 'pen_g': 'add r0, r5, r6', 'pen_c': 'cmp r8, #0'}
def apply(asm, at, arm9, a9base, ov, base):
    """-> code to put at `at`; patches overlay 14 (bytearray ov at base) and arm9"""
    code = asm(SRC, at); find = lambda k: at + code.index(asm(LABELS[k], at)); type_o, delete, penx, full, file, pen_f, pen_g, pen_c = (find(k) for k in LABELS); file -= 4
    type_t = at + code.index(asm('push {r4, r5, r6, lr}', at), type_o - at + 4)
    def put(a, old, src):
        i = a - base; assert struct.unpack_from('<I', ov, i)[0] == old, f'{a:08x}: {struct.unpack_from("<I", ov, i)[0]:08x}'; ov[i:i + 4] = asm(src, a)
    w = lambda a: struct.unpack_from('<I', ov, a - base)[0]
    for a, b in ((0x022bd790, 0x022bd808), (0x022becbc, 0x022bed2c)): put(a, w(a), f'bl {type_o}'); put(a + 4, w(a + 4), f'b {b}')      # officers: button A, touch
    for a, nops in ((0x022b6738, (0x022b673c, 0x022b6748, 0x022b674c, 0x022b6750)), (0x022b7974, (0x022b7978, 0x022b7984, 0x022b7988, 0x022b798c))):      # treasures
        assert w(a) & 0xfff000f0 == 0xe18000b0, hex(a); put(a, w(a), f'bl {type_t}')
        for n in nops: put(n, w(n), 'mov r0, r0')
    for a in (0x022bd780, 0x022b6704, 0x022becb8, 0x022b7950): assert w(a) >> 24 == 0x0a, hex(a); put(a, w(a), 'mov r0, r0')      # first tab: types, no list of kanji
    put(DELETE, 0xe92d4000, f'b {delete}')
    for a in (0x022ada7c, 0x022adb44, 0x022adc14, 0x022ae69c): put(a, 0xe1a00009, f'bl {penx}')
    put(0x022a75b0, 0xe1a0000b, f'bl {pen_f}'); put(0x022a7664, 0xe1a00004, f'bl {pen_g}')      # upper screen: family, given
    put(0x022b2da0, 0xe1a00006, f'bl {pen_c}'); put(0x022b2dec, struct.unpack('<I', asm('bl 0x02084644', 0x022b2dec))[0], 'mov r0, r0'); put(0x022b2df4, struct.unpack('<I', asm('bl 0x020846e0', 0x022b2df4))[0], 'mov r0, r0')      # "... will be created" of a treasure (empty cells are not drawn, they would move the pen); the text behind both names follows the last letter (r4 = x)
    for a, r in ((0x022b1e00, 1), (0x022b1e40, 1), (0x022b2e20, 0), (0x022b2e60, 0)): put(a, 0xe280402c | r << 16, f'bl {pen_c + 20}')
    # officer files: "Shibata Katsuie 1522-1583" was cut at the spaces into name, reading, years. Now: the whole name (in the buffer of the reading, the larger one), years with "-"; both rows change buffers, the second stays empty
    for a in (0x022a5a84, 0x022a5eac): put(a, struct.unpack('<I', asm('bl 0x020adde0', a))[0], f'bl {file}')
    for a, n in ((0x022a5aec, 0x20), (0x022a5b10, 0x10), (0x022a5f04, 0x20), (0x022a5f2c, 0x10)): assert w(a) & 0xffff0fff == 0xe28d0030 - n, hex(a); ov[a - base] = n
    i = 0x0203c2c4 - a9base; assert arm9[i:i + 4] == asm(f'bl {STRCAT}', 0x0203c2c4); arm9[i:i + 4] = asm(f'b {full}', 0x0203c2c4)      # family + given: a space between names in letters
    pool = at + len(code); code += bytes(-len(code) % 4); pool = at + len(code)
    for k, c in enumerate(KEYS): code += c.encode() + b'\0\0\0'; struct.pack_into('<I', ov, TABLE - base + 4 * k, pool + 4 * k)
    assert len(KEYS) == 55; return code
