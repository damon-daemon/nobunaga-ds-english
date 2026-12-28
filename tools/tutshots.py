"""Tutorial screenshots (pictures 540-666, even numbers) in English; called through draw.py. Ground = the English panel picture where the screenshot shows a panel (what differs between
the Japanese and the English panel is taken over), otherwise the old letters are taken out and the hole is filled from around. Text = the letters of the game with their shadow (glyphs()), at the
positions of the real English screens (12 px high cells, x y = upper left corner)."""
import functools
import numpy as np
import draw, patch, pics
W, RED, GRN, YEL, GREY, BLK = (251, 251, 251), (251, 138, 138), (138, 251, 138), (251, 251, 138), (113, 113, 113), (0, 0, 0)
@functools.cache
def font():
    a = bytearray(open(pics.R + '/work/arm9.bin', 'rb').read()); patch.glyph_bang(a); w = patch.prop_font(a); f, l = patch.HALF_FONT - patch.B, patch.HALF_LIST - patch.B
    ix = [patch.u32(a, patch.PIXELS + 4 * i) for i in range(72)]; out = {}
    for c in range(0x21, 0x7f):
        n = a.find(bytes([c]), l, l + 288) - l
        if n >= 0: g = a[f + 24 * n:f + 24 * n + 24]; out[chr(c)] = w[c], np.array([[g[ix[y * 6 + x]] >> (6 - 2 * (x & 3)) & 3 for x in range(6)] for y in range(12)])
    return out
def glyphs(t):
    """12 rows: 0 nothing, 1 ink, 2 shadow"""
    m = np.zeros((12, 7 * len(t) + 8), int); x = 0; near = ' 0123456789'
    for i, c in enumerate(t):
        if c == ' ': x += 6 if i and t[i - 1] in near or i + 1 < len(t) and t[i + 1] in near else patch.SPACE; continue
        w, g = font()[c]; s = m[:, x:x + 6]; s[g > 0] = g[g > 0]; x += w
    return m[:, :x]
width = lambda t: glyphs(t).shape[1]
near = lambda a, c, d: (np.abs(a - np.array(c)).max(-1) <= d)
def grow(m):
    o = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            s = np.roll(m, (dy, dx), (0, 1)); o |= s
    return o

class Shot(draw.Pic):
    def __init__(s, i, panel=None, pal=None):
        super().__init__(i, 256, 8); s.a = np.array(s.image())[:192].astype(int); s.jp = s.a.copy(); s.en = None
        if panel:
            q = draw.JOBS[panel](panel); j, e = (np.array(q.image(p))[:192].astype(int) for p in (q.old, q.p)); s.en = e; ch = (j != e).any(2); ok = np.abs(s.a - j).max(2) <= 48; s.a[ch & ok] = e[ch & ok]; s.panel_jp = j
    def fill(s, box, m, v=1):
        """fill the marked pixels of the box from those around them (never from other letters), v = weight of the rows above and below"""
        x0, y0, x1, y1 = max(0, box[0] - 3), max(0, box[1] - 3), min(256, box[2] + 3), min(192, box[3] + 3); a = s.a[y0:y1, x0:x1].astype(float); k = np.zeros(a.shape[:2], bool)
        k[box[1] - y0:box[3] - y0, box[0] - x0:box[2] - x0] = m; bad = np.zeros_like(k)
        for c in (W, RED, GRN, YEL): bad |= near(a, c, 45)
        ok = ~k & ~bad; done = ok.copy()
        def mean(done):
            p, n = np.pad(a * done[..., None], ((1, 1), (1, 1), (0, 0))), np.pad(done.astype(float), 1); S = 0; N = 0
            for dy, dx, g in ((0, 1, 3), (0, -1, 3), (1, 0, v), (-1, 0, v)): S = S + g * np.roll(p, (dy, dx), (0, 1)); N = N + g * np.roll(n, (dy, dx), (0, 1))
            return S[1:-1, 1:-1], N[1:-1, 1:-1]
        for _ in range(300):
            S, N = mean(done); new = ~done & (N > 0)
            if not new.any(): break
            a[new] = S[new] / N[new][:, None]; done |= new
        for _ in range(60): S, N = mean(done); h = ~ok & (N > 0); a[h] = S[h] / N[h][:, None]
        o = s.a[y0:y1, x0:x1]; o[k] = a[k].round()
    def wipe(s, x0, y0, x1, y1, ink=None, how=''):
        """old letters out. how: '' = letters of the colour ink (default: the brightest) with their shadow, 'h' = the same, filled along the row, 'row' = gold button: whole box, one colour per row, 'flat' = one colour, 'all' = whole box from around; on a panel: the ground of the English panel"""
        b = s.a[y0:y1, x0:x1]
        if s.en is not None and not how: s.a[y0:y1, x0:x1] = s.en[y0:y1, x0:x1]; return
        if how == 'row':
            gold = (b[..., 0] - b[..., 2] > 25) & (b.sum(2) > 90) & ~near(b, YEL, 60); rows = [np.median(b[r][gold[r]], 0) if gold[r].sum() > 2 else None for r in range(len(b))]; good = [r for r, c in enumerate(rows) if c is not None]
            for r in range(len(b)): s.a[y0 + r, x0:x1] = rows[min(good, key=lambda g: abs(g - r))]
            return
        if how == 'flat': m = grow((b.max(2) > 90)); s.a[y0:y1, x0:x1] = np.median(b[~m], 0) if (~m).any() else BLK; return
        if how == 'all': s.fill((x0, y0, x1, y1), np.ones(b.shape[:2], bool)); return
        s.fill((x0, y0, x1, y1), grow(near(b, ink or s.ink(x0, y0, x1, y1), 45)), .02 if how == 'h' else 1)
    def ink(s, x0, y0, x1, y1):
        c = s.jp[y0:y1, x0:x1].reshape(-1, 3); u, n = np.unique(c, axis=0, return_counts=True); u = u[n >= 4]; return tuple(u[u.sum(1).argmax()])
    def text(s, x, y, t, col=W, al='l'):
        g = glyphs(t); w = g.shape[1]; x = x - w if al == 'r' else x - w // 2 if al == 'c' else x; assert 0 <= x and x + w <= 257, (s.i, t, x, w)
        g = g[:, :256 - x]; h = min(12, 192 - y); b = s.a[y:y + h, x:x + g.shape[1]]; b[g[:h] == 2] = BLK; b[g[:h] == 1] = col; return x + w
    def put(s, box, x, y, t, col=None, al='l', how=''): c = col or s.ink(*box); s.wipe(*box, how=how); return s.text(x, y, t, c, al)
    def letters(s, cx, y, t, f, col, edge=BLK, left=None):
        """other fonts of draw.py; col = colour or list from the top down"""
        w, k = draw.ink(t, f); x = left if left is not None else cx - w // 2; k = {(x + i, y + j) for i, j in k}
        if edge is not None:
            for i, j in {(i + a, j + b) for i, j in k for a in (-1, 0, 1) for b in (-1, 0, 1)}:
                if 0 <= i < 256 and 0 <= j < 192: s.a[j, i] = edge
        for i, j in k:
            if i < 256: s.a[j, i] = col if isinstance(col, tuple) else col[min(j - y, len(col) - 1)]
    def done(s):
        P = np.array(s.P[:256]); used = np.unique(np.frombuffer(s.old, np.uint8)); used = used[used > 0]; ch = (s.a != s.jp).any(2); u, k = np.unique(s.a[ch], axis=0, return_inverse=True)
        d = ((u[:, None] - P[used][None]) ** 2 * np.array([2, 4, 3])).sum(2); n = np.frombuffer(bytes(s.p), np.uint8).copy().reshape(-1, 256); q = n[:192]; q[ch] = used[d.argmin(1)][k.ravel()]; s.p = bytearray(n.tobytes()); return s

N = {k: v for k, v in (x.split('=') for x in '''yo=Imagawa Yoshimoto|uj=Imagawa Ujizane|it=Itami Yasunao|ka=Katsurayama Ujimoto|om=Okabe Motonobu|ku=Kuno Muneyoshi|ok=Okabe Masatsuna|od=Okubo Tadasuke|mo=Matsudaira Motoyasu
|ho=Honda Masanobu|is=Ishikawa Kazumasa|os=Okudaira Sadayoshi|ii=Iio Tsuratatsu|an=Asahina Nobuoki|ud=Udono Nagateru|in=Ii Naochika|ha=Hattori Hanzo|ay=Asahina Yasutomo|hm=Hayashi Michikatsu|ni=Niwa Nagahide|se=Imagawa Sena'''.replace('\n', '').split('|'))}
def head(s, t, x1=250): s.wipe(3, 2, x1, 15, W); s.text(8, 2, t)
# ---------------------------------------------------------------- panels
def officer(s, clan, rank, kin, name, castle, title='', post='', act='No', tags=True):
    s.wipe(86, 8, 250, 35); s.wipe(115, 39, 250, 67); x = s.text(88, 9, clan); x = s.text(max(130, x + 12), 9, rank)
    if kin: s.text(max(172, x + 12), 9, 'Kin')
    s.text(88, 23, name); s.text(117, 40, castle)
    if title: x = s.text(117, 54, title); s.text(x + 12, 54, post)
    if not tags: return
    s.wipe(38, 160, 64, 187); s.text(39, 161, 'None'); s.text(39, 175, act)
    for k, t in enumerate('Farm Trade Build Recr Dipl Voll Pots Chrg MGun Ninja Tea Swrd Monk'.split()):
        r, c = (0, k) if k < 5 else (1, k - 5) if k < 9 else (2, k - 9); tag(s, 104 + 28 * c, 97 + 18 * r, t)
def tag(s, x, y, t):
    b = s.jp[y + 1:y + 14, x + 1:x + 25].reshape(-1, 3); u, n = np.unique(b, axis=0, return_counts=True); L = u.sum(1); hi = u[L > .75 * L.max()]; nh = n[L > .75 * L.max()]; ink = tuple(hi[nh.argmax()])
    mid = (L < .6 * L.max()) & (L > 60); g = u[mid][n[mid].argmax()] if mid.any() else u[n.argmax()]; s.a[y + 1:y + 14, x + 1:x + 25] = g; s.letters(x + 13, y + 4, t, 'mid', ink)
def castle(i, date, clan='Imagawa'):
    s = Shot(i, 49); s.wipe(88, 9, 252, 28); s.wipe(69, 28, 194, 42); s.wipe(90, 42, 196, 72); x = s.text(89, 11, clan); s.text(x + 12, 11, 'Constable of Totomi', s.ink(136, 10, 186, 24)); g = GRN; x = s.text(71, 29, 'Suruga', g); s.text(x + 17, 29, 'Sunpu Castle', g)
    s.text(91, 44, N['yo']); s.text(91, 59, N['yo']); dates(s, date); return s
def dates(s, date): s.wipe(14, 173, 86, 187, W, 'letters'); s.text(18, 174, date)
def corps(i):
    s = Shot(i, 357); s.a[63:77, 158:206] = s.jp[63:77, 158:206]; s.wipe(87, 29, 250, 44); x = s.text(89, 30, 'Imagawa'); s.text(x + 12, 30, N['yo']); dates(s, '1560, Month 5'); return s
def prisoner(i, say):
    s = Shot(i, 527); officer(s, 'Oda', 'Elder', '', N['hm'], 'Kiyosu Castle', 'Sr. 6th Lower', 'Gov. of Sado', tags=False); s.wipe(17, 124, 236, 172); s.wipe(112, 98, 129, 112); draw_int(s)
    for k, t in enumerate(say): s.text(20, 125 + 14 * k, t)
    return s
def draw_int(s): s.a[98:112, 112:129] = s.en[98:112, 112:129]
def princess(i):
    s = Shot(i, 338); s.wipe(123, 30, 250, 45); s.wipe(123, 62, 250, 95); s.text(125, 32, N['se']); s.text(125, 64, N['yo']); s.wipe(15, 112, 238, 172)
    for k, t in enumerate(("Imagawa Yoshimoto's adopted daughter; Lady", 'Tsukiyama. Wed Tokugawa Ieyasu; fell out with', 'him over his Oda alliance after Okehazama.', 'Suspected of a Takeda plot, killed by her husband.')): s.text(18, 113 + 14 * k, t)
    return s
# ---------------------------------------------------------------- lists: header cells (x, text), rows
def table(i, title, heads, rows, col=None, ranks=(), foot=((67, 'Prev'), (135, 'OK'), (207, 'Next')), names=100, cx=0):
    s = Shot(i); head(s, title)
    for x0, x1, t in heads: s.wipe(x0, 22, x1, 36, how='row'); s.text((x0 + x1) // 2, 23, t, W, 'c')
    for k, r in enumerate(rows):
        y = 38 + 13 * k; s.put((3, y - 1, names, y + 12), 4, y, N[r], how='h')
        if ranks: s.put((cx - 19, y - 1, cx + 20, y + 12), cx, y, ranks[k], al='c', how='h')
    for x, t in foot: h = 14 if len(foot) == 3 else 16; s.wipe(x - h, 158, x + h, 171, how='row'); s.text(x, 158, t, W, 'c')
    return s
NAME = (30, 74, 'Name'); LAND = [NAME, (103, 128, 'POL'), (131, 156, 'Farm'), (159, 184, 'Comm.'), (187, 212, 'Build')]; TWO = ((90, 'Prev'), (181, 'Next')); UNIT = [NAME, (103, 128, 'Unit'), (131, 168, 'Troops'), (171, 196, 'Can.'), (199, 224, 'Ships')]
def units(i, title, rows):
    s = table(i, title, UNIT, rows)
    for k in range(len(rows)): y = 38 + 13 * k; s.put((102, y - 1, 129, y + 12), 104, y, 'Inf.', how='h')
    return s
def sortie(i):
    s = units(i, 'Choose 19 officers to sortie', 'ud in ii ha uj it ka ay mo'.split()); bar(s, 11); return s
def bar(s, left):
    """guide bar at the bottom: labels out, from x = left on; stays empty, because the tutorial always lays its own bar over it and longer labels would look out behind it"""
    src = s.jp[174:188, :left]; n = 256 - left; s.a[174:188, left:] = np.concatenate([src[:, ::-1], src] * (n // left + 1), 1)[:, :n]
# ---------------------------------------------------------------- maps
FILL = [(251, 251, 251)] * 3 + [(235, 235, 235)] * 2 + [(211, 211, 211)] * 2 + [(186, 186, 186)] * 5
def maps(i, title='', menu='', dim=(), top=21, sel=0):
    s = Shot(i)
    if title: head(s, title, 253)
    for k, t in enumerate(menu.split()):
        y = top + 19 * k; button(s, 214 if k == sel else 218, y); f = draw.fit(t, 39, ('pix', 'pix1', 'pix2', 'pix3'), i)
        s.letters(235 - (k == sel), y + 3, t, f, [tuple(int(c * .55) for c in q) for q in FILL] if k in dim else FILL)
    return s
def button(s, x0, y):
    """old lettering out: every row keeps the darker / plainer pixels of the ground, mean of the row in three parts"""
    b = s.jp[y + 1:y + 15, x0 + 2:254]; lo = b.max(2) - b.min(2); ok = (lo > 24) & (b.sum(2) > 90) & (b.sum(2) < 640)
    for r in range(b.shape[0]):
        v = b[r][ok[r]]; v = v if len(v) > 3 else b[ok]
        if len(v): c = np.median(v, 0); s.a[y + 1 + r, x0 + 2:254] = c
def plate(s, x0, y0, x1, y1, t):
    b = s.jp[y0 + 1:y1 - 1, x0 + 1:x1 - 1]; s.a[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = np.median(b[(b.sum(2) < 330) & (b.sum(2) > 40)], 0); s.letters((x0 + x1) // 2, (y0 + y1) // 2 - 5, t, 'pix', FILL)
def domains(i): s = Shot(i); plate(s, 100, 54, 200, 72, 'Main Castle Domain'); plate(s, 50, 140, 151, 159, 'Branch Domain'); return s
def castles(i): s = Shot(i); plate(s, 130, 108, 174, 127, 'Main'); plate(s, 82, 132, 126, 151, 'Branch'); return s
def plotmap(i):
    s = Shot(i); head(s, 'Choose the castle to plot against')
    for x, y, w, t in ((21, 123, 30, 'Owari'), (93, 123, 62, 'Kiyosu'), (165, 123, 62, 'Okawachi'), (93, 141, 62, 'Inuyama')): c = GREY if x > 160 else W; s.wipe(x, y, x + w, y + (15 if x < 30 else 13), c, 'h'); s.text(x + 1, y + 1, t, c)
    return s
# ---------------------------------------------------------------- development, plots, corps, council
def develop(i, plan):
    s = Shot(i)
    for x0, y0, x1, x, y, t, c in ((6, 17, 32, 7, 18, 'Period', RED), (6, 29, 40, 7, 30, '1 mo.' if plan else '0 mo.', W), (6, 45, 32, 7, 46, 'Gold', RED), (6, 69, 52, 7, 70, '/3485 left' if plan else '/5155 left', W), (6, 86, 19, 7, 87, 'Fm', GRN), (30, 86, 43, 31, 87, 'Com', GRN),
        (6, 98, 19, 7, 99, 'Bld', GRN), (30, 98, 43, 31, 99, 'Off', GRN), (16, 115, 41, 17, 116, 'Lead', GRN)): s.wipe(x0, y0, x1, y0 + 13, c); s.text(x, y, t, c)
    for k, t in enumerate(('Farm', 'Trade', 'Build')): tag(s, 152 + 30 * k, 113, t)
    if plan:
        s.wipe(6, 2, 116, 15, W); s.wipe(66, 2, 116, 15, YEL); x = s.text(8, 2, 'Plains to Field'); s.text(x + 12, 2, 'Cost:100', YEL); s.put((42, 115, 92, 128), 43, 116, N['ok'], W)
        for k, t in enumerate(('Fields', 'Town', 'Goods', 'Village', 'Smithy', 'Market', 'Cancel', 'OK')): x, y = 51 + 51 * (k % 4), 137 + 18 * (k // 4); s.wipe(x - 21, y, x + 21, y + 13, how='row'); s.text(x, y, t, W, 'c')
    else:
        head(s, 'Choose the officers for development')
        for x, y, t, c in ((67, 138, 'Officers', W), (189, 138, 'Plan', W), (67, 156, 'All Return', W), (189, 156, 'OK', GREY)): s.wipe(x - 40, y - 1, x + 40, y + 13, how='row'); s.text(x, y, t, c, 'c')
    return s
def confirm(i):
    s = Shot(i)
    for x0, y0, x1, y1 in ((57, 14, 250, 74), (34, 91, 80, 106), (162, 91, 205, 106), (60, 113, 200, 141)): s.wipe(x0, y0, x1, y1, W)
    for x0, x1, t in ((4, 32, 'Aim'), (129, 157, 'Period')): s.wipe(x0, 91, x1, 106, GRN); s.text(x0 + 1, 93, t, GRN)
    for x, y, t in ((58, 16, N['uj']), (58, 32, 'I have no confidence at all this time.'), (58, 46, 'They say Kiyosu Castle is'), (58, 60, 'proof against ninja...'), (36, 93, 'Kiyosu Castle'), (163, 93, '1 mo.')): s.text(x, y, t)
    s.text(125, 115, 'Carry out the plot.', W, 'c'); s.text(125, 129, 'Are you sure?', W, 'c')
    for x, t in ((91, 'Yes'), (147, 'No')): s.wipe(x - 17, 157, x + 17, 169, how='row'); s.letters(x, 158, t, 'pix', FILL)
    return s
def change(i):
    s = Shot(i); head(s, 'Change the unit of ' + N['yo'])
    for x0, x1, y, t, c in ((4, 28, 22, 'Trps', RED), (64, 77, 22, '', RED), (118, 155, 22, 'Move', RED), (178, 214, 22, 'Off.', RED), (4, 41, 36, 'Horses', RED), (70, 107, 36, 'Guns', RED), (136, 173, 36, 'Cannon', RED), (190, 227, 36, 'Ships', RED), (10, 35, 54, 'Unit', GRN), (70, 107, 54, 'Troops', GRN), (154, 180, 54, 'Can.', GRN), (202, 228, 54, 'Ship', GRN)): s.wipe(x0, y, x1, y + 12, c, 'flat'); s.text(x0 + 1, y, t, c)
    s.wipe(35, 54, 60, 66, W, 'flat'); s.text(35, 54, 'Inf.')
    for x, t in ((30, 'Unit'), (76, 'Troops'), (122, 'Cannon'), (168, 'Ships'), (224, 'OK')): s.wipe(x - 19, 76, x + 19, 90, how='row'); s.text(x, 77, t, W, 'c')
    for k, t in enumerate(('Infantry', 'Cavalry', 'Guns', 'M. Guns')):
        x = 41 + 58 * k; box = (x - 18, 146, x + 18, 163); c = tuple(int(v) for v in s.ink(*box)); s.wipe(*box, how='all'); s.letters(x, 150, t, draw.fit(t, 50, ('pix', 'pix1', 'pix2'), i), c)
    return s
def rice(i):
    s = Shot(i); head(s, 'Enter the rice.')
    for x0, x1, y, t, c in ((25, 49, 25, 'Trps', RED), (85, 109, 25, 'Off.', RED), (25, 49, 39, 'Rice', RED), (157, 169, 39, '', RED), (136, 170, 25, '1 mo.', W), (204, 231, 25, 'rice', W), (110, 151, 39, 'months)', W)): s.wipe(x0, y - 1, x1, y + 13, c); s.text(x0 + 1, y, t, c)
    s.wipe(172, 141, 184, 153, how='row'); s.text(172, 142, 'OK'); return s
def supplies(i):
    s = Shot(i); head(s, 'Enter the supplies')
    for x, t in ((13, 'Gold'), (127, 'Trps')): s.wipe(x, 24, x + 24, 39, RED); s.text(x + 1, 26, t, RED)
    for x, t in ((13, 'Hors'), (127, 'Guns')): s.wipe(x, 38, x + 24, 53, RED); s.text(x + 1, 40, t, RED)
    for x in (72, 186):
        for y in (24, 38): s.wipe(x, y, x + 13, y + 15, RED)
    for x, t, c in ((30, 'Gold', W), (76, 'Troops', GREY), (122, 'Horses', GREY), (168, 'Guns', GREY), (224, 'OK', GREY)): s.wipe(x - 17, 66, x + 17, 80, how='row'); s.text(x, 67, t, c, 'c')
    s.wipe(172, 145, 184, 157, how='row'); s.text(172, 146, 'OK', GREY); return s
def council(i, forms, staff):
    s = Shot(i); head(s, 'Set up your units')
    for x0, x1, y, t in ((43, 80, 20, 'C-in-C'), (55, 80, 35, 'Strat.'), (55, 80, 48, 'Deputy'), (55, 80, 87, 'Rice')): s.wipe(x0, y - 1, x1, y + 13, GRN); s.text(77, y, t, GRN, 'r')
    for y in (20, 35, 48, 61, 87):
        if y in staff: s.wipe(80, y - 1, 146, y + 13, W); s.text(80, y, N[staff[y]])
        if y in forms: s.wipe(186, y - 1, 215, y + 13, YEL); s.text(188, y, forms[y], YEL)
    s.wipe(78, 102, 128, 117, RED); s.wipe(157, 102, 172, 117, W); s.text(126, 103, 'Units out', RED, 'r')
    for k, t in enumerate(('Strategist', 'Deputy', 'Quartermaster', 'C-in-C Form.', 'Dep. Form.', 'Done')): x, y = 55 + 72 * (k % 3), 129 + 20 * (k // 3); s.wipe(x - 31, y, x + 31, y + 13, how='row'); s.text(x, y, t, W, 'c')
    return s
def formation(i):
    s = Shot(i, 3246); s.wipe(6, 2, 210, 15, W, 'letters'); s.text(8, 2, 'Choose the formation of ' + N['yo']); s.wipe(62, 22, 124, 36, W, 'letters'); s.text(92, 23, 'Crane Wing', W, 'c')
    s.wipe(72, 139, 138, 169, W, 'letters'); s.text(74, 140, 'Moon/Yoke'); s.text(74, 155, 'Arrow/Snake'); return s
# ---------------------------------------------------------------- battle
def field(i, title='Choose a unit', officers=True, guide=0):
    s = Shot(i); head(s, title)
    if officers:
        s.a[17:31, 187:237] = pics_rgb(622)[17:31, 187:237] if i in (626, 628, 630) else s.jp[33:47, 187:237]; s.text(212, 18, 'Officers', W, 'c')
    if guide: bar(s, guide)
    return s
@functools.cache
def pics_rgb(i): return np.array(pics.image(i, 256, 8))[:192].astype(int)
def battle(i, unit='', kind='', apt='', form='', rider='', gate=False):
    s = Shot(i, 365); j = s.panel_jp
    if np.abs(s.jp[100:120, 212:252] - j[100:120, 212:252]).max(2).mean() > 14:      # sign lit: brighter than in the panel (the attacker's never is)
        s.a[98:121, 210:254] = s.en[98:121, 210:254]; w = draw.ink('Defend', 'pix2')[0]; s.letters(0, 105, 'Defend', 'pix2', [(150, 220, 251)] * 3 + [(105, 195, 251)] * 3 + [(65, 160, 251)] * 6, (8, 40, 200), (216 + 251 - w + 1) // 2)
    s.wipe(60, 0, 106, 14); s.wipe(148, 0, 206, 14); s.text(14, 1, N['hm']); s.text(152, 1, N['yo'])
    s.wipe(18, 82, 62, 96); s.text(20, 83, 'Oda'); s.wipe(200, 82, 240, 96); s.text(238, 83, 'Imagawa', W, 'r')
    s.wipe(8, 122, 54, 135); s.text(13, 123, '5/19'); s.wipe(204, 122, 253, 136); s.text(206, 123, 'Grass')
    if gate: s.text(236, 123, 'Gate')
    s.wipe(172, 165, 222, 191)
    for x, y, t in ((173, 166, 'Bld'), (188, 166, 'Nin'), (203, 166, 'Can'), (184, 180, 'Ironclad')): s.text(x, y, t, GREY)
    if unit:
        s.wipe(16, 165, 172, 179); s.text(17, 166, N[unit]); y = s.ink(112, 165, 137, 179); x = s.text(113, 166, 'Inf.', y); s.text(137, 166, apt)
        if form: s.text(146, 166, form, s.ink(148, 165, 172, 179))
        if rider: c = s.ink(147, 179, 172, 191); s.wipe(146, 179, 178, 191); s.text(146, 180, 'Rider ' + rider, c)
    return s
S7 = 'yo uj ka it om ku ok'.split()
def off(i, *a, **k): s = Shot(i, 332); officer(s, *a, **k); return s
YO = 'Imagawa', 'Daimyo', 'Kin', N['yo'], 'Sunpu Castle', 'Jr. 5th Lower', 'V-Min. Civil'
SHOTS = {540: lambda i: maps(i, 'Lord Imagawa Yoshimoto, your orders?'), 542: lambda i: castle(i, '1560, Month 2'), 544: lambda i: maps(i, 'Corps, development, building, moving', 'Deploy Info Intrigue Diplo. Court Castle Daimyo Back'), 546: castles, 548: domains,
    550: lambda i: develop(i, False), 552: lambda i: table(i, 'Choose the officers to take part', LAND, 'yo uj it ka om ku ok'.split()), 554: lambda i: off(i, *YO), 556: lambda i: table(i, 'Choose the magistrate', LAND, 'ok ku ka om it'.split(), foot=TWO),
    558: lambda i: off(i, 'Imagawa', 'General', '', N['ku'], 'Sunpu Castle'), 560: lambda i: develop(i, True), 562: lambda i: maps(i, '', 'Corps Develop Build Dispatch Summon Back', sel=1), 564: lambda i: castle(i, '1560, Month 2'), 566: lambda i: castle(i, '1560, Month 4'),
    568: lambda i: table(i, 'Choose the officer to make your kinsman', [NAME, (103, 128, 'Loyal'), (131, 168, 'Status'), (171, 196, 'Age')], 'od mo ho is it os ii ku an'.split(), ranks='Captain Commander Captain General Commander Captain General General General'.split(), cx=151, foot=TWO),
    570: lambda i: off(i, 'Imagawa', 'Commander', 'Kin', N['mo'], 'Okazaki Castle'), 572: lambda i: table(i, 'Choose the princess to marry off', [(20, 56, 'Name'), (90, 140, 'Husband')], ['se'], foot=TWO), 574: princess, 576: plotmap,
    578: lambda i: table(i, 'Choose the officer for this task', [NAME, (103, 128, 'Loyal'), (131, 168, 'Status'), (171, 196, 'INT')], S7, ranks='Daimyo Elder Commander Commander General General Captain'.split(), cx=151),
    580: lambda i: off(i, 'Imagawa', 'Elder', 'Kin', N['uj'], 'Sunpu Castle', 'Jr. 5th Lower', 'V-Min. Justice'), 582: confirm, 584: lambda i: castle(i, '1560, Month 5'),
    586: lambda i: table(i, 'Choose the staff officers', [NAME, (103, 140, 'Status'), (143, 168, 'WAR'), (171, 196, 'CMD')], S7, ranks='Daimyo Elder Commander Commander General General Captain'.split(), cx=122),
    588: lambda i: off(i, *YO), 590: lambda i: units(i, 'Choose an officer to change the unit.', 'yo ka it om ku ok'.split()), 592: lambda i: off(i, *YO), 594: change, 596: rice, 598: supplies, 600: lambda i: maps(i, 'Choose a target'), 602: corps,
    604: lambda i: maps(i, 'Wait here without acting', 'Attack Organise Split Supply Pursue Move Back', dim=(0, 1, 3, 4), sel=5), 608: corps, 610: sortie, 612: lambda i: off(i, 'Imagawa', 'General', '', N['ud'], 'Sunpu Castle', act='Yes'),
    614: lambda i: council(i, {20: 'None'}, {20: 'yo', 87: 'is'}), 664: lambda i: council(i, {20: 'Scale', 48: 'Crane', 61: 'Yoke'}, {20: 'yo', 35: 'is', 48: 'ay', 61: 'mo', 87: 'ii'}), 616: formation,
    618: lambda i: field(i, 'Imagawa, place your units', False), 634: lambda i: field(i, 'Imagawa, place your units', False), 620: battle, 646: battle, **{i: lambda i: battle(i, 'yo', 'Inf.', 'E', 'Geese', '8', gate=i == 632) for i in (624, 632, 636, 640)},
    650: lambda i: battle(i, 'ni', 'Inf.', 'E'), 654: lambda i: battle(i, 'om', 'Inf.', 'C'), **{i: lambda i: field(i, guide=40) for i in (626, 628, 638, 644, 652)}, 630: lambda i: field(i, 'Choose a target'), 642: lambda i: field(i, 'Choose a target', False, 40), 648: lambda i: field(i, 'Choose a target', False, 136),
    656: lambda i: maps(i, "Decide the prisoner's fate", 'Recruit Release Behead'), 658: lambda i: prisoner(i, ('......', 'I have no wish to speak', 'of anything now...')), 666: lambda i: prisoner(i, ('...Very well...', 'It cannot be helped now.'))}
PLAIN = 606, 622, 660, 662        # no lettering
def shot(i): return SHOTS[i](i).done()
