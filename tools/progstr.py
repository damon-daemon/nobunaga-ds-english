"""Strings of the program (main code and overlays): labels, help lines, system messages, tutorial, scenario intros.

tl/progstr/*.txt: "KEY<TAB>English", KEY = <A9 | overlay number>:<address>; \\n = new line, \\r = carriage return, \\e = the escape byte (\\eC4 = colour 4), \\x1f\\x3a = move the pen by 0x3a - 0x20 pixels; "-" = keep the Japanese; # = comment.
A string without a line takes the English of another string with the same Japanese.
Every string that has English and plain pointers to it (literals, pointer tables) can be placed anywhere: its old slot goes into a pool of its image, together with the slots of
debug output (only ever passed to DEBUG_PRINT, which does nothing); the English is packed into the pool, the rest goes to EXTRA (tools/patch.py, always in memory).
Packed tables (TABLES, char[n][stride] with no pointers per entry): copied to EXTRA with STRIDE bytes per entry; every reader is `ldr base; mov #stride; mla` and is changed.

progstr.py show IMAGE [FROM TO] [--todo] [--use]  strings (key, widest line in pixels x lines, Japanese, English); --use = in the order in which the game points to them ;  check [FILE] = errors, and English with wider or more lines ;  stats"""
import collections, functools, glob, os, re, struct, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TL = R + '/tl/progstr'
A9 = 0x02000000; DEBUG_PRINT = 0x0204fd28
FONT_TABLE = 0x02142654, 0x02142654 + 4 * 0x1e40     # pointers to the characters of the font
TABLES = [('A9', 0x020e58a4, 5, 4), ('A9', 0x020e58b8, 5, 5), ('A9', 0x020e5910, 5, 59), ('A9', 0x02132a0c, 5, 8), ('A9', 0x021359b8, 9, 24), ('A9', 0x0213a8a8, 5, 7), ('13', 0x022f4284, 6, 8), ('13', 0x022f42b4, 6, 10)]
INPLACE = [('13', 0x022f4224, 4, 3)]                     # packed table that keeps its place and stride (English up to stride - 1 letters)
MORE = [('A9', a) for a in (0x021329cc, 0x02134bdc, 0x0213588c, 0x0213a114, 0x0213a714, 0x0214e748, 0x02151584, 0x0215185c, 0x0214a2b4)] + [('00', 0x0224ac40), ('00', 0x0224ba44), ('02', 0x0225fdbc),
    ('05', 0x02290f3c), ('05', 0x02290fd4), ('08', 0x0227b218), ('09', 0x0227c2b4), ('09', 0x0227c370), ('09', 0x0227c424), ('10', 0x0227295c), ('13', 0x022f09ac), ('13', 0x022f2820), ('14', 0x022dda98),
    ('15', 0x022ea794), ('15', 0x022eaa64), ('15', 0x022eaf9c), ('15', 0x022eb264), ('15', 0x022edef8), ('15', 0x022edf88), ('15', 0x022f04ac), ('A9', 0x0214e81c), ('02', 0x0225fbc4), ('14', 0x022e233c), ('14', 0x022e2380), ('14', 0x022e3200), ('15', 0x022e9818), ('A9', 0x021370f8), ('05', 0x02291068), ('15', 0x022f0184), ('15', 0x022e8e40)]   # text behind data that is not text: the rule below would drop it
NAME_PARTS = [('A9', 0x02132a5c, 0x02132b20), ('A9', 0x0213547c, 0x021355ac)]    # pieces of random names
CONV = re.compile(r'%[-+ #0]*\d*(?:\.\d+)?[hl]?[diouxXcsp%]')
JP = re.compile('[\u3041-\u30fe\u4e00-\u9fff\uff66-\uff9d]')
CHARS = re.compile('[\r\n\x1b -~\u3000-\u3020\u3041-\u30fe\u4e00-\u9fff\uff01-\uff9f\u2010-\u2026\u203b\u2190-\u2193\u25a0-\u25ef\u2605\u2606\u2460-\u2473\u00d7\u00f7]+')
STRIDE = 16
LIMITS = [('A9', 0x02150404, 0x02151304, 40)]          # help line of the map: 0x020d8b60 copies 40 bytes
al = lambda n: n + 3 & ~3
class Image:
    def __init__(self, tag, base, data):
        self.tag, self.base, self.data = tag, base, bytes(data); self.end = base + len(data); self.words = collections.defaultdict(list)
        for i, (w,) in enumerate(struct.iter_unpack('<I', self.data[:len(data) & ~3])):
            a = base + 4 * i
            if 0x02000000 <= w < 0x02300000 and not (tag == 'A9' and FONT_TABLE[0] <= a < FONT_TABLE[1]): self.words[w].append(a)
        self.loads = collections.defaultdict(list)       # literal -> instructions (ldr rX, [pc, #n])
        for i, (w,) in enumerate(struct.iter_unpack('<I', self.data[:len(data) & ~3])):
            if w & 0x0f7f0000 == 0x051f0000: self.loads[base + 4 * i + 8 + (w & 0xfff if w >> 23 & 1 else -(w & 0xfff))].append(base + 4 * i)
    def u32(self, a): return struct.unpack_from('<I', self.data, a - self.base)[0]
    def text(self, a):
        i = a - self.base; e = self.data.find(b'\0', i)
        try: return self.data[i:e].decode('cp932')
        except UnicodeDecodeError: return None
    def callee(self, at):
        """First function called after the instruction at (address, or None: an indirect call or a branch comes first)."""
        for a in range(at + 4, min(at + 100, self.end - 3), 4):
            w = self.u32(a)
            if w >> 24 & 15 == 11: o = w & 0xffffff; return a + 8 + 4 * (o - ((o & 0x800000) << 1))
            if w >> 24 == 0xea or w & 0x0fffffd0 == 0x012fff10: return None
class String:
    def __init__(self, img, a, jp): self.img, self.a, self.jp = img, a, jp; self.key = f'{img.tag}:{a:08x}'; self.refs, self.debug, self.table = [], False, None
    @property
    def size(self): return len(self.jp.encode('cp932')) + 1
def survey(images):
    """images {tag: (base, bytes)}, clean -> [String] in address order: Japanese text with a pointer to it, and the entries of TABLES."""
    im = {t: Image(t, b, d) for t, (b, d) in images.items()}; out = []
    for t, i in im.items():
        for a in sorted(i.words):
            if not i.base <= a < i.end: continue
            joined = a > i.base and i.data[a - i.base - 1]       # right behind data that is not text
            if joined and a % 4: continue
            if any(t == n and lo <= a < hi for n, lo, hi in NAME_PARTS) or any(t == n and b <= a < b + s * c for n, b, s, c in TABLES + INPLACE): continue
            x = i.text(a)
            if not x or not JP.search(x) or not CHARS.fullmatch(x) or len(x.encode('cp932')) < 2 or len(x) == 2 and x.isascii(): continue
            if (t, a) not in MORE and not re.search('[\u3041-\u30fe\u4e00-\u9fff]', x) and len(x) < 3: continue
            if joined and (t, a) not in MORE and not re.search('%\\d*[sd]', x) and (len(x) < 5 or len(re.findall('[\u3041-\u30fe]', x)) < 2): continue
            s = String(i, a, x); s.refs = [(t, r) for r in i.words[a]]
            if t == 'A9': s.refs += [(q, r) for q, j in im.items() if q != t for r in j.words.get(a, [])]
            s.debug = all(im[q].loads.get(r) and all(im[q].callee(l) == DEBUG_PRINT for l in im[q].loads[r]) for q, r in s.refs); out.append(s)
        for n, b, s, c in TABLES + INPLACE:
            if n == t:
                for k in range(c):
                    x = String(i, b + k * s, i.text(b + k * s)); x.table = (b, s, k); out.append(x)
    order = list(im); out.sort(key=lambda s: (order.index(s.img.tag), s.a)); return im, out
def from_rom(rom, arm9): return {'A9': (A9, bytes(arm9)), **{f'{n:02}': (o.ramAddress, bytes(o.data)) for n, o in sorted(rom.loadArm9Overlays().items())}}
@functools.cache
def from_work():
    im = {'A9': (A9, open(R + '/work/arm9.bin', 'rb').read())}
    for p in sorted(glob.glob(R + '/work/ov/*.bin')): im[p[-15:-13]] = (int(p[-12:-4], 16), open(p, 'rb').read())
    return survey(im)
def load():
    out = {}
    for p in sorted(glob.glob(TL + '/*.txt')):
        for n, l in enumerate(open(p, encoding='utf-8').read().split('\n'), 1):
            if not l.strip() or l[0] == '#': continue
            k, tab, e = l.partition('\t')
            if not tab or not re.fullmatch(r'(A9|\d\d):[0-9a-f]{8}', k): raise ValueError(f'{os.path.basename(p)} line {n}: {l!r}')
            if k in out: raise ValueError(f'{os.path.basename(p)} line {n}: {k} given twice')
            out[k] = re.sub(r'\\x([0-9a-f]{2})', lambda m: chr(int(m[1], 16)), e).replace('\\r', '\r').replace('\\n', '\n').replace('\\e', '\x1b')
    return out
def english(strings, tl):
    """-> {key: English}, [errors]"""
    mem, out, errs, keys = {}, {}, [], {s.key for s in strings}
    for s in strings:
        if tl.get(s.key, '-') != '-' and not s.table: mem.setdefault(s.jp, tl[s.key])
    errs += [f'{k}: no such string' for k in tl if k not in keys]
    for s in strings:
        e = tl.get(s.key, None if s.debug or s.table else mem.get(s.jp))
        if e in (None, '-'): continue
        if not e.isascii(): errs.append(f'{s.key}: not ASCII: {e!r}')
        elif CONV.findall(re.sub('\x1b.\\d', '', e)) != CONV.findall(re.sub('\x1b.\\d', '', s.jp)): errs.append(f'{s.key}: % fields differ: {e!r} / {CONV.findall(s.jp)}')
        elif any(s.img.tag == t and lo <= s.a <= hi and len(e) > n for t, lo, hi, n in LIMITS): errs.append(f'{s.key}: {len(e)} letters, the game keeps 40: {e}')
        else: out[s.key] = e
    return out, errs
def apply(images, arm9, overlays, tl, extra):
    """Write the English. arm9: bytearray, overlays {tag: bytearray} (both changed), extra = address for what does not fit -> bytes for it, counts."""
    im, strings = survey(images); en, errs = english(strings, tl)
    if errs: raise ValueError('tl/progstr:\n' + '\n'.join(errs))
    buf = {'A9': arm9, **overlays}; tail, tails = bytearray(), {}; st = collections.Counter()
    def put(t, a, b): o = a - im[t].base; buf[t][o:o + len(b)] = b
    for t, i in im.items():
        mine = [s for s in strings if s.img is i]; free, want = [], []
        for s in mine:
            e = en.get(s.key)
            if s.table: continue
            if not s.debug and e is None: continue
            room = al(s.a + s.size) - s.a; o = s.a - i.base + s.size
            if any(i.data[o:s.a - i.base + room]): room = s.size
            for x in range(s.a + 1, s.a + room):         # a pointer into the middle: the string stays where it is
                if x in i.words: room = 0; st['pointer inside'] += 1; break
            if room: free.append([s.a, s.a + room])
            if e is not None: want.append((e.encode() + b'\0', s))
        gaps = []
        for a, b in sorted(free):
            if gaps and gaps[-1][1] == a: gaps[-1][1] = b
            else: gaps.append([a, b])
        for g in gaps: put(t, g[0], bytes(g[1] - g[0])); g[0] = al(g[0])
        placed = {}
        for b, s in sorted(want, key=lambda x: -len(x[0])):
            a = placed.get(b)
            if a is None:
                fit = [g for g in gaps if g[1] - g[0] >= len(b)]
                if fit: g = min(fit, key=lambda g: g[1] - g[0]); a = g[0]; put(t, a, b); g[0] = al(a + len(b)); st['in the pool'] += 1
                elif b in tails: a = tails[b]
                else: a = tails[b] = extra + len(tail); tail += b + bytes(-len(b) % 4); st['in EXTRA'] += 1
                placed[b] = a
            for q, r in s.refs: put(q, r, struct.pack('<I', a))
            st['strings'] += 1
    for t, base, stride, n in TABLES:
        tab = b''.join((en[k].encode() if (k := f'{t}:{base + stride * i:08x}') in en else im[t].text(base + stride * i).encode('cp932')).ljust(STRIDE, b'\0') for i in range(n))
        assert len(tab) == n * STRIDE, f'{base:08x}: an entry is over {STRIDE - 1} letters'
        i = im[t]; a = extra + len(tail); tail += tab; assert i.words[base]
        for lit in i.words[base]:
            assert i.loads[lit], f'{lit:08x} is not loaded'; put(t, lit, struct.pack('<I', a))
            for ld in i.loads[lit]:            # the first entry alone may be read: then there is no mla behind it
                w = i.u32(ld); reg = w >> 12 & 15; k = [x for x in range(ld + 4, ld + 20, 4) if i.u32(x) & 0x0fe000f0 == 0x00200090 and i.u32(x) >> 12 & 15 == reg]
                if not k: assert w >> 28 == 0, f'{ld:08x}: how is the table read?'; continue
                m = i.u32(k[0]); ops = {m & 15, m >> 8 & 15}
                v = [x for x in range(ld - 12, k[0], 4) if i.u32(x) & 0x0fff0fff == 0x03a00000 | stride and i.u32(x) >> 12 & 15 in ops]
                assert len(v) == 1, f'{ld:08x}: stride not found'; put(t, v[0], struct.pack('<I', i.u32(v[0]) & ~0xfff | STRIDE)); st['table readers'] += 1
    for t, base, stride, n in INPLACE:
        for i in range(n):
            if (e := en.get(f'{t}:{base + stride * i:08x}')) is not None: assert len(e) < stride, e; put(t, base + stride * i, e.encode().ljust(stride, b'\0'))
    for s in strings:                      # copied to a buffer by a loop with a fixed count: n x 2 bytes, then the last one
        if s.key not in en or s.table or s.size % 2 == 0: continue
        for q, r in s.refs:
            i = im[q]
            for ld in i.loads.get(r, []):
                reg = i.u32(ld) >> 12 & 15; a = [x for x in range(ld + 4, ld + 20, 4) if i.u32(x) & 0x0fff0fff == 0x04d00001 | reg << 16]     # ldrb rN, [reg], #1
                c = [x for x in range(ld + 4, ld + 20, 4) if i.u32(x) & 0x0fff0fff == 0x03a00000 | s.size // 2]
                if not a: continue
                assert len(c) == 1, f'{s.key}: copy loop at {ld:08x}'; put(q, c[0], struct.pack('<I', i.u32(c[0]) & ~0xfff | max(s.size // 2, (len(en[s.key]) + 1) // 2))); st['copy loops'] += 1
    return bytes(tail), st
@functools.cache
def letter():
    import patch
    return patch.widths(open(R + '/work/arm9.bin', 'rb').read())
def width(t):
    """Widest line in pixels, lines. Letters as drawn by tools/patch.py, single-byte Japanese 6 px, full-width 12; a % field = its number, or 12 (%d) / 36 (%s)."""
    t = t.replace('\r', ''); t = CONV.sub(lambda m: '6' * int(re.sub(r'\D', '', m[0].split('.')[0]) or (6 if m[0][-1] == 's' else 2)), re.sub('\x1b.\\d?', '', t)); w = letter()
    return max(sum(w[ord(c)] if c < '\x80' else 6 if '\uff61' <= c <= '\uff9f' else 12 for c in l) for l in t.split('\n')), len(t.rstrip('\n').split('\n'))
esc = lambda s: s.replace('\r', '\\r').replace('\n', '\\n').replace('\x1b', '\\e')
if __name__ == '__main__':
    im, strings = from_work(); tl = load(); en, errs = english(strings, tl); cmd = sys.argv[1] if len(sys.argv) > 1 else 'stats'
    a = [x for x in sys.argv[2:] if x[0] != '-']
    if cmd == 'show':
        lo, hi = [int(x, 16) for x in a[1:3]] if len(a) > 2 else (0, 1 << 32)
        for s in sorted(strings, key=lambda s: min(r for _, r in s.refs) if s.refs else s.a) if '--use' in sys.argv else strings:
            if s.img.tag == a[0] and lo <= s.a <= hi and not s.debug and not ('--todo' in sys.argv and (s.key in en or s.key in tl)): print(s.key, '%dx%d' % width(s.jp), esc(s.jp), esc(en.get(s.key, tl.get(s.key, ''))), sep='\t')
    elif cmd == 'check':
        only = {l.split('\t')[0] for l in open(f'{TL}/{a[0]}.txt', encoding='utf-8')} if a else None; print('\n'.join(errs) or 'no errors')
        for s in strings:
            if s.key in en and (not only or s.key in only):
                (w, n), (jw, jn) = width(en[s.key]), width(s.jp)
                if w > max(jw, 24) or n > jn: print(f'wide {s.key} {w}x{n} (Japanese {jw}x{jn})  {esc(en[s.key])}')
    else:
        for t in im:
            m = [s for s in strings if s.img.tag == t]; r = [s for s in m if not s.debug]
            if m: print(t, len(r), 'strings,', len(m) - len(r), 'debug,', sum(s.key in en for s in r), 'English,', sum(tl.get(s.key) == '-' for s in r), 'kept')
