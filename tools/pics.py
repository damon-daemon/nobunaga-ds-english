"""Pictures of romfile.bin. Numbers = the ones the code uses (table entry N + 1 of the file: 16 = map 'identity', 17 = first picture).
pics.py sheet OUT.png N [N...|A-B]  contact sheet;  pics.py one N OUT.png [WIDTH [BPP]]"""
import os, re, struct, sys
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = open(R + '/work/fs/romfile.bin', 'rb').read(); T = struct.unpack_from('<3248I', F)
def off(i): return T[i + 1] + 4
def size(i): return struct.unpack_from('<I', F, T[i + 1])[0] if T[i + 1] else 0
def data(i): return F[off(i):off(i) + size(i)]
def known():
    """from work/picuse.txt: picture -> (palette, width or None)"""
    global H; H = {}; K = {}; fn = ''
    for l in open(R + '/work/picuse.txt'):
        if l[0] == '#': fn = l.split()[1]; continue
        p = l.split()[2:]
        if fn in ('0201cbe0', '0201d134', '020d3458', '020d408c'): a, b, w = p[1], p[3], '256'
        elif fn in ('020d2e74', '020d31c4', '0201f1d4', '0201f260', '0201f344', '0201f3c8', '0201f4a4', '020d4234'): continue
        else:
            a, b, w = p[0], p[1], p[2]
            if a.isdigit() and p[3].isdigit() and int(p[3]): H.setdefault(int(a), int(p[3]))
        if a.isdigit() and int(a) > 16: K.setdefault(int(a), (int(b) if b.isdigit() and int(b) else None, int(w) if w.isdigit() and int(w) else None))
    return K
K = known()
def pal(i):
    d = data(i); d = d[:len(d) & ~1]; v = struct.unpack(f'<{len(d) // 2}H', d); P = [tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10)) for c in v[:256]]
    return P + [(0, 0, 0)] * (256 - len(P))
def ispal(i): return size(i) in (0x20, 0x40, 0x80, 0x200, 0x140, 0x180) 
def palof(i):
    p = K.get(i, (None,))[0]
    if p: return p
    return next(j for j in list(range(i + 1, 3246)) + [18] if ispal(j))
def width(i): return (K.get(i) or (0, None))[1] or {0x4800: 256}.get(size(i), 256)
def bpp(i):
    """from the width and height in the code; otherwise full screens 8 bit, the rest 4"""
    if i in H: return size(i) * 8 // (width(i) * H[i]) if size(i) * 8 // (width(i) * H[i]) in (4, 8) else 4
    return 8 if size(i) in (0xc000, 0x10000) else 4
def pixels(i, w=None, b=None):
    d = data(i); b = b or bpp(i); w = w or width(i)
    if b == 4: d = bytes(x for c in d for x in (c & 15, c >> 4))
    im = Image.new('P', (w, max(8, -(-len(d) // (w * 8)) * 8)))
    for k in range(len(d) // 64): im.paste(Image.frombytes('P', (8, 8), d[k * 64:k * 64 + 64]), (k % (w // 8) * 8, k // (w // 8) * 8))
    return im
def image(i, w=None, b=None, p=None):
    im = pixels(i, w, b); im.putpalette([c for q in pal(p or palof(i)) for c in q]); return im.convert('RGB')
def sheet(L, out, cols=4):
    ims = [(i, image(i)) for i in L]; rows = []; x = y = h = 0; pos = []
    for i, m in ims:
        if x + m.width > cols * 260: x = 0; y += h + 14; h = 0
        pos.append((x, y)); x += m.width + 4; h = max(h, m.height)
    S = Image.new('RGB', (cols * 260, y + h + 14), (90, 0, 90)); D = ImageDraw.Draw(S)
    for (i, m), (x, y) in zip(ims, pos): D.text((x, y), f'{i} {size(i):x} {bpp(i)}b p{palof(i)}', fill=(255, 255, 0)); S.paste(m, (x, y + 12))
    S.save(out); print(out, S.size)
def nums(a):
    for x in a:
        p, _, q = x.partition('-')
        for i in range(int(p), int(q or p) + 1):
            if size(i) and not ispal(i) and size(i) % 32 == 0: yield i
if __name__ == '__main__':
    if sys.argv[1] == 'sheet': sheet(list(nums(sys.argv[3:])), sys.argv[2])
    else: image(int(sys.argv[2]), *map(int, sys.argv[4:])).save(sys.argv[3])
