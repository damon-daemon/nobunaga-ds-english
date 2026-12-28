"""genames.py : names the game makes itself: princesses (16 historical + 100 single kanji) and the captains of units without an officer (a first and a second half). The kanji tables are replaced by letters
(tl/names/princesses.json up to 7 letters, captains.json halves up to 4), family and given name get a space between them. Called by patch.py; whole names of officers come from 0203c294 (`full` in nameentry.py) or from six places that join the two parts themselves (messages): these use the routine here too, for captains and registered officers."""
import json, os, struct
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/tl/names/'
STRCAT = 0x02012618
SRC = f'''
    ldrb r2, [r1]
    sub r2, r2, #0x21
    cmp r2, #0x5e
    bhs join
    ldrb r2, [r0]
    cmp r2, #0
    beq join
    mov ip, r0
len:
    ldrb r2, [ip], #1
    cmp r2, #0
    bne len
    ldrb r2, [ip, #-2]
    cmp r2, #0x20
    beq join
    mov r3, r1
len2:
    ldrb r2, [r3], #1
    cmp r2, #0
    bne len2
    sub r2, ip, r0
    sub r3, r3, r1
    add r2, r2, r3
    cmp r2, #17
    movls r2, #0x20
    strbls r2, [ip, #-1]
    movls r2, #0
    strbls r2, [ip]
join:
    ldr ip, =0x{STRCAT:x}
    bx ip
'''
def rows(l, n, size):
    assert len(l) == n and all(0 < len(x) < size and x.isascii() for x in l), [x for x in l if len(x) >= size] or len(l); return b''.join(x.encode().ljust(size, b'\0') for x in l)
def apply(asm, at, arm9, base):
    """-> code and tables to put at `at`; patches arm9"""
    p, c = json.load(open(R + 'princesses.json')), json.load(open(R + 'captains.json'))
    code = asm(SRC, at); code += bytes(-len(code) % 4); girls = at + len(code); code += rows(p['historical'] + p['generated'], 116, 8); first = at + len(code); code += rows(c['first'], 35, 5); code += bytes(-len(code) % 4)
    def put(a, old, new):
        i = a - base; new = asm(new, a) if isinstance(new, str) else struct.pack('<I', new); old = asm(old, a) if isinstance(old, str) else struct.pack('<I', old)
        assert arm9[i:i + 4] == old, f'{a:08x}: {arm9[i:i + 4].hex()}'; arm9[i:i + 4] = new
    for a, r, b, m in ((0x02053a84, 1, 0x02053a94, 0x02053a98), (0x02053b8c, 2, 0x02053b98, 0x02053ba0), (0x02051d54, 2, 0x02051d60, 0x02051d68), (0x02051e44, 1, 0x02051e54, 0x02051e58)):      # one table for all 116: every index takes the way of the generated ones
        put(a, f'cmp r{r}, #0x10', f'cmp r{r}, #0'); put(b, f'subge r{r}, r{r}, #0x10', f'subge r{r}, r{r}, #0'); put(m, 'movge r0, #3', 'movge r0, #8')
    for a in (0x020522b8, 0x02053aac, 0x02053bc8): put(a, 0x0213547c, girls)
    for a in (0x02053bac, 0x02051d74, 0x02025a58, 0x0202cf5c, 0x0202f794, 0x02031078, 0x02031108, 0x02031280): put(a, f'bl {STRCAT}', f'bl {at}')
    put(0x02026e5c, 'mov r2, #3', 'mov r2, #5'); put(0x02027254, 0x02132aa8, first); i = 0x02132a5c - base; assert arm9[i:i + 2] == '吉'.encode('cp932'); arm9[i:i + 75] = rows(c['second'], 15, 5)
    # ranks in lists: centred in 36 pixels, but never to the left of the column ("Commander" ran into the loyalty number)
    for a, o, n in ((0x020a2660, 'rsb r1, r0, #6', 'add r1, r0, r0, lsl #1'), (0x020a2664, 'add r2, r5, #2', 'rsb r1, r1, #20'), (0x020a2668, 'mov r0, #3', 'bic r1, r1, r1, asr #31'), (0x020a266c, 'mla r0, r1, r0, r2', 'add r0, r1, r5')): put(a, o, n)
    # years of a princess, "Ichi 1547-1583": the splitter knew only the Japanese dash between the years
    for a, o, n in ((0x020ade7c, 'cmp sb, #0x81', 'cmp sb, #0x2d'), (0x020ade84, 'ldrb r8, [r0, #1]', 'mov r0, r0'), (0x020ade88, 'cmp r8, #0x60', 'mov r0, r0'), (0x020ade90, 'addeq r0, r0, #1', 'mov r0, r0')): put(a, o, n)
    put(0x020e8178, 0x004c0003, 0x005e0003)      # lists of treasures: name column 76 -> 94 pixels (the lists end 20 pixels before the scroll bar; 100 names are wider than 76, the widest has 96)
    # tables of 3 bytes an entry: directions ("Okazaki Castle N3 W2", place of a corps) and grades in messages ("has risen to B")
    for a, jp, en in ((0x0213a13c, '北東南西', 'NESW'), (0x0213a148, 'ＥＤＣＢＡＳ', 'EDCBAS')):
        old = b''.join(x.encode('cp932') + b'\0' for x in jp); i = a - base; assert arm9[i:i + len(old)] == old, hex(a); arm9[i:i + len(old)] = b''.join(x.encode().ljust(3, b'\0') for x in en)
    return code
