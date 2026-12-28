"""English lettering in the pictures of romfile.bin (same size, same palette). Picture numbers as in the code (notes/pictures.md).
draw.py [N...]  draw, write work/gfx/en/N.png (before above after, x 3);  put(romfile) is called by build.py.
Fonts: 'pix' (tools/pixfont.py, capitals 9 px), 'mid' and 'small' (tools/tinyfont.py, 7 px / 5 px capitals), 'game' (the letters of the game as drawn by tools/patch.py)."""
import functools, os, struct, sys
from PIL import Image
import pics, pixfont, tinyfont
R = pics.R

# ---------------------------------------------------------------- letters: (width, {(x, y)}), y 0 = top of the capitals
@functools.cache
def game():
    import patch
    a = bytearray(open(R + '/work/arm9.bin', 'rb').read()); patch.glyph_bang(a); w = patch.prop_font(a); f, l = patch.HALF_FONT - patch.B, patch.HALF_LIST - patch.B
    idx = [patch.u32(a, patch.PIXELS + 4 * i) for i in range(72)]; out = {' ': (patch.SPACE, set())}
    for c in range(0x21, 0x7f):
        n = a.find(bytes([c]), l, l + 288) - l
        if n >= 0: g = a[f + 24 * n:f + 24 * n + 24]; out[chr(c)] = w[c], {(x, y) for y in range(12) for x in range(6) if g[idx[y * 6 + x]] >> (6 - 2 * (x & 3)) & 3 == INK}
    return out
INK = 1
def ink(t, font):
    if font[-1].isdigit():  # 'pix2' = 2 px narrower: letters moved together where their rows leave most room
        n = int(font[-1]); font = font[:-1]; w, k = ink(t, font); cut = []
        for i in range(1, len(t)):
            a, b = ink(t[:i], font), ink(t[:i + 1], font); r = b[1] - a[1]; gap = min((x - u for x, y in r for u, v in a[1] if abs(y - v) <= 1), default=9)
            if gap > 1: cut.append((-gap, i, min(x for x, _ in r)))
        if len(cut) < n: return 999, k
        for _, i, x0 in sorted(sorted(cut)[:n], key=lambda c: -c[1]): k = {(x - (x >= x0), y) for x, y in k}
        return w - n, k
    if font == 'pix':
        g = pixfont.glyphs(); s = set(); x = 0
        for c in t: s |= {(x + i, y - 3) for y, b in enumerate(g[c][0]) for i in range(8) if b & 0x80 >> i}; x += g[c][1]
        return x - 1, s
    if font == 'game':
        g = game(); s = set(); x = 0
        for c in t: s |= {(x + i, y) for i, y in g[c][1]}; x += g[c][0]
        top = min(y for c in 'HE' for _, y in g[c][1]); return x - 1, {(i, y - top) for i, y in s}
    w, _, s = tinyfont.render(t, tinyfont.MID if font == 'mid' else tinyfont.SMALL); return w, s
CAP = {'pix': 9, 'mid': 7, 'small': 5, 'game': 9}
def lum(c): return (c[0] * 3 + c[1] * 6 + c[2]) / 10

class Pic:
    def __init__(s, i, w, b, p=None):
        s.i, s.w, s.b = i, w, b; m = pics.pixels(i, w, b); s.p = bytearray(m.tobytes()); s.h = m.height; s.P = pics.pal(p or pics.palof(i)); s.old = bytes(s.p)
    def bytes(s):
        o = bytearray()
        for k in range(s.w * s.h // 64):
            x, y = k % (s.w // 8) * 8, k // (s.w // 8) * 8
            for r in range(8): o += s.p[(y + r) * s.w + x:(y + r) * s.w + x + 8]
        if s.b == 4: o = bytes(o[k] | o[k + 1] << 4 for k in range(0, len(o), 2))
        return bytes(o[:pics.size(s.i)])
    def image(s, p=None): m = Image.frombytes('P', (s.w, s.h), bytes(p or s.p)); m.putpalette([c for q in s.P for c in q]); return m.convert('RGB')
    def clear(s, box, v=0):
        for y in range(box[1], box[3]): s.p[y * s.w + box[0]:y * s.w + box[2]] = bytes([v]) * (box[2] - box[0])
    def near(s, c, skip=0):
        m = s.__dict__.setdefault('memo', {}); k = (*c, skip)      # palette and old picture never change: remember the answers (most of the build time)
        if k not in m: m[k] = s.nearest(c, skip)
        return m[k]
    def nearest(s, c, skip):
        import numpy as np
        if 'used' not in s.__dict__: s.used = list(set(s.old)); s.pal3 = np.array([s.P[j] for j in s.used], float)
        d = s.pal3 - np.array(c, float); q = 2 * d[:, 0] ** 2 + 4 * d[:, 1] ** 2 + 3 * d[:, 2] ** 2
        if skip in s.used: q[s.used.index(skip)] = np.inf
        return s.used[int(q.argmin())]
    def erase(s, box):
        """take the old lettering out of a textured ground: every row from its left and right neighbours, with the grain of the row"""
        x0, y0, x1, y1 = box; memo = {}
        for y in range(y0, y1):
            def side(xs): c = [s.P[s.old[y * s.w + x]] for x in xs if 0 <= x < s.w]; return c and [sum(q[k] for q in c) / len(c) for k in range(3)]
            l, q = side(range(x0 - 3, x0)), side(range(x1, x1 + 3)); l = l or q; q = q or l
            for x in range(x0, x1):
                t = (x - x0 + .5) / (x1 - x0); c = tuple(round(u + (v - u) * t) for u, v in zip(l, q)); memo.setdefault(c, None)
                if memo[c] is None: memo[c] = s.near(c)
                s.p[y * s.w + x] = memo[c]
    def stamp(s, x, y, t, font, fill, edge):
        """fill = index, or list of indices from the top of the capitals down; edge = index around the letters or None"""
        w, k = ink(t, font); k = {(x + i, y + j) for i, j in k}
        if edge is not None:
            for i, j in {(i + a, j + b) for i, j in k for a in (-1, 0, 1) for b in (-1, 0, 1)} - k:
                if 0 <= i < s.w and 0 <= j < s.h: s.p[j * s.w + i] = edge
        for i, j in k:
            assert 0 <= i < s.w and 0 <= j < s.h, (s.i, t, i, j); s.p[j * s.w + i] = fill if isinstance(fill, int) else fill[max(0, min(j - y, len(fill) - 1))]
        return w
def fit(t, w, fonts, what):
    for f in fonts:
        if ink(t, f)[0] <= w: return f
    raise SystemExit(f'{what}: {t!r} is {ink(t, fonts[-1])[0]} px, box {w}')

# ---------------------------------------------------------------- menus: cells of 40 x 16 (text at most 38 px), 6 per row
MENU = {34: 'Deploy Info Intrigue Diplo. Court Castle Daimyo Back', 35: 'Corps Develop Build Dispatch Summon Back', 36: 'Daimyo Province Castle Officer Corps Develop Build Back',
    37: 'Incite Revolt Rumours Sway Murder Ploy Back', 38: 'Alliance Marry Absorb Demand Tribute Break Aid Back', 39: 'Title Outlaw Pardon Present Slander Back', 40: 'Recruit Buy Sell Delegate Back',
    41: 'Retire Betroth Reward Banish Back', 43: 'Daimyo Province Castle Officer Unit Map Other Back', 44: 'Princess Title Post Items Goods Goal Back', 46: 'Castle Repair Levee Road Raze Move Back',
    47: 'Attack Organise Split Supply Pursue Wait Back', 354: 'Alliance Officer Castle Items Princess Back', 356: 'Attack Organise Split Supply Pursue Move Back', 519: 'Recruit Release Behead Details',
    531: 'Alliance Officer Castle Back', 532: 'Items Princess Back', 533: 'Castle Back', 534: 'Back', 3245: 'Officer Back',
    394: 'Ruse Rider Ploy Officer Retreat Back Wait', 395: 'Move Attack Wait Back', 396: 'Normal Charge Bows Guns Cannon Form.A Volley Gate Wait Back', 397: 'Rattle Taunt Arson Spirit Feud Hinder Back',
    398: 'Form Rally Parley Inspire Sortie Incite Back', 399: 'Fence Mound Wreck Climb Back', 400: 'Arms Policy Info Back', 401: 'Infantry Pikes Bows Back', 402: 'Attack Guard Join Retreat Back', 403: 'Attack Wait Back', 404: 'Info'}
# wider cells: x0, y0, x1, text
WIDE = {42: [(0, 0, 63, 'Settings'), (64, 0, 126, 'Editor'), (127, 0, 184, 'Save'), (185, 0, 238, 'Load'), (0, 16, 40, 'End')], 45: [(0, 0, 63, 'Goal'), (64, 0, 126, 'Officers'), (128, 0, 168, 'Back')],
    355: [(0, 0, 66, 'Change Goal'), (72, 0, 112, 'Back')], 405: [(0, 0, 64, 'Unit List'), (64, 0, 128, 'Delegate'), (128, 0, 192, 'Settings'), (0, 16, 64, 'Suspend'), (64, 16, 128, 'End')]}
FILL = [15, 15, 15, 14, 14, 13, 13, 12, 12, 12, 12, 12]
def menu(i):
    s = Pic(i, 256, 4); cells = WIDE.get(i) or [(k % 6 * 40, k // 6 * 16, k % 6 * 40 + 40, t) for k, t in enumerate(MENU[i].split())]
    for x0, y0, x1, _ in cells:
        for y in range(y0, y0 + 16): s.p[y * 256 + x0:y * 256 + min(x1, 226 if y0 else 240)] = bytes(min(x1, 226 if y0 else 240) - x0)
    for x0, y0, x1, t in cells:
        f = fit(t, x1 - x0 - 1, ('pix', 'pix1', 'pix2', 'pix3'), i); s.stamp(x0 + (x1 - x0 - ink(t, f)[0]) // 2, y0 + 3, t, f, FILL, 1)
    return s
# ---------------------------------------------------------------- lists of lines (216 x 120, 17 px per line) and headings (128 x 16)
LINES = {293: 'Continue|New Game|New Officers & Treasures|Tutorial|Options', 294: 'Normal Play|Short Play|New Daimyo Play', 499: "Officer File: Nobunaga's Ambition|Officer File: Others|Historic Events",
    500: 'Create New Officer|Edit New Officer|Delete New Officer|Create New Treasure|Edit New Treasure|Delete New Treasure', 501: 'Fictional Start|Rebellion Start|Successor Start'}
def lines(i):
    s = Pic(i, 216, 4); n = LINES[i].split('|'); s.clear((0, 0, 216, s.h))
    for k, t in enumerate(n): fit(t, 212, ('pix',), i); s.stamp((216 - ink(t, 'pix')[0]) // 2, 17 * k + 3, t, 'pix', FILL, 1)
    return s
HEAD = {303: 'Game Menu', 304: 'Select Scenario', 305: 'Select Clan', 306: 'Settings', 490: 'Officer File', 491: 'Historic Events', 492: 'Glossary', 493: 'Officers & Treasures', 494: 'New Daimyo Play',
    495: 'Short Play', 496: 'Fictional Start', 497: 'Rebellion Start', 498: 'Successor Start', 539: 'Tutorial'}
def head(i): s = Pic(i, 128, 4, 302); s.clear((0, 0, 128, 16)); fit(HEAD[i], 124, ('pix',), i); s.stamp(2, 3, HEAD[i], 'pix', FILL, 1); return s
SCEN = ['1546 Mar^Coming of Age', '1551 Mar^Nobunaga Heir', '1560 May^Okehazama', '1570 Sep^Encirclement', '1577 Sep^Tedorigawa', '1582 Mar^Honnoji', '1583 Apr^Shizugatake', '1584 Mar^Komaki', '1586 Jan^Kyushu', '1589 Nov^Odawara', '1570 Sep^War of Kings']
def scen(i):
    s = Pic(i, 256, 4)
    if i == 296:
        s.clear((0, 32, 240, 104))
        for k in range(9): t = 'Watch Mode' if k == 8 else f'{k + 1} Player' + 's' * (k > 0); s.stamp(k % 3 * 80 + (80 - ink(t, 'pix')[0]) // 2, 39 + k // 3 * 24, t, 'pix', 15, 1)
        return s
    s.clear((0, 32, 240, 128))
    for k, t in enumerate(SCEN):
        d, n = t.split('^'); x, y = k % 3 * 80, 32 + k // 3 * 24; s.stamp(x + 1, y + 2, str(k), 'mid', 13, 1); w = ink(d, 'mid')[0]; s.stamp(x + 78 - w, y + 2, d, 'mid', 13, 1)
        f = fit(n, 78, ('game',), i); s.stamp(x + (80 - ink(n, f)[0]) // 2, y + 12, n, f, 15, 1)
    return s
def yesno(i):
    s = Pic(i, 256, 4); s.clear((128, 40, 176, 72))
    for t, y in (('Yes', 44), ('No', 60)): s.stamp(152 - ink(t, 'pix')[0] // 2, y, t, 'pix', 15, 1)
    return s
TAG = {32: ('Farm Trade Build', 28), 346: ('Farm Trade Build Recr Dipl Voll Pots . Chrg MGun Ninja Tea Swrd Monk', 32)}
def tag(i):
    s = Pic(i, 256, 4); L, w = TAG[i]; f, e = (11, 1) if i == 32 else (15, 1)
    for k, t in enumerate(L.split()):
        if t == '.': continue
        n = 8 if i == 346 else 9; x, y = k % n * w, k // n * 16; g = [c for v in range(y + 2, y + 13) for c in s.old[v * 256 + x + 2:v * 256 + x + 25] if 2 < c < 9]; g = max(set(g), key=g.count)
        s.clear((x + 1, y + 1, x + 26, y + 15 - (i == 346)), g); s.stamp(x + 14 - ink(t, 'mid')[0] // 2 - 1, y + 4, t, 'mid', f, e)
    return s

# ---------------------------------------------------------------- panels: 'x0-x1 yc text [l|r|c] [limit]': box of the old label (12-13 px high around yc), text left / right aligned, at most from / to `limit`
OFFICER = '88-112 45 Castle r 60|88-112 60 Title r 60|9-33 83 Loyal l 37|65-89 83 Merit l 91|120-144 83 Serv. l 147|167-179 83 y l|188-212 83 Age r|236-248 83 _'
def stats(xs, y): return '|'.join(f'{x}-{x + 12} {y} {t} l' for x, t in zip(xs, 'POL WAR CMD INT INF CAV GUN NAV'.split()))
ROW = (5, 42, 79, 116, 153, 177, 202, 227)
BATTLE = '8-41 109 Attack l|216-249 109 Defend c|113-142 7 C-in-C c|117-139 21 Men m|117-139 34 Spirit m|117-139 47 Units m|117-139 60 Rice m|19-26 130 / l|44-51 130 _|' + '|'.join(f'{x}-{x + 12} 185 {t} l' for x, t in ((3, 'WAR'), (39, 'CMD'), (75, 'INT'), (111, 'POL')))
FORM = '233-247 110 No c|185-251 46 Formation c|33-58 146 Good l|33-58 161 Weak l|177-202 131 Attack l 209|177-202 146 Guard l|177-202 161 Move l'
PANEL = {49: '88-89 50 _|88-89 65 _|225-228 89 _|225-228 105 _|65-88 50 Daimyo r 58|65-88 65 Lord r|199-223 42 Pres. l 226|199-223 59 Amity l 226|6-31 89 Gold l|74-99 89 Rice l|6-31 105 Men l|74-99 105 Hurt l|6-31 121 Horse l 33|74-99 121 Guns l|6-43 137 Defence l 46|147-171 89 Ofcr l|197-225 89 Idle r|147-171 105 Here l|204-225 105 Out r',
    307: '96-128 57 Pres. l|170-202 57 Prov. l|96-128 75 Cast. l|170-202 75 Ofcrs l|96-128 93 Troops l 134',
    328: '109-112 34 _|109-112 48 _|109-112 63 _|88-109 34 Base r|88-109 48 Post r|88-109 63 Title r|17-41 87 Pres. l 44|81-106 87 Amity l 108|146-171 87 Wed r|197-222 87 Ally r|20-45 101 Prov. l 47|72-96 101 Cast. l 99|130-153 101 Ofcr l|186-211 101 Court l 214|30-66 115 Men c|134-159 115 Cann. l 162|186-211 115 Ships l 214',
    330: '88-112 35 Base r|88-148 57 Total Prestige l 162|53-77 90 Rule r|121-145 90 Main r|179-203 90 Branch r 170|53-77 104 Fame r|53-77 118 Post r|53-77 132 Title r|29-77 146 Marriages r|29-77 160 Kyoto r|29-77 174 Citations r',
    332: OFFICER + '|9-34 102 Pol. l|9-34 116 War l|9-34 130 Cmd. l|9-34 144 Int. l|13-37 167 Order l|13-37 181 Act l|82-106 181 Inf. r|124-148 181 Cav. r|166-190 181 Guns r|207-232 181 Navy r', 334: OFFICER,
    336: '94-119 42 Name l|94-119 60 Type l|94-119 74 Grade l 122|94-119 88 Owner l 123|37-62 123 Stat l|37-62 138 Unit l|133-158 123 Call. l|133-158 138 Skill l', 338: '98-123 37 Name r|98-123 55 Born r|110-123 70 Father r 90|110-123 84 Husb. r 90',
    340: '3-28 28 Lord l|127-164 28 Defence l 168|219-231 28 TWR l|17-40 43 Ofcr l|74-98 43 Here l|131-154 43 Out l|188-218 43 Idle l|50-75 65 Gold c|85-109 65 Rice c|120-144 65 Horse c|155-179 65 Guns c|189-214 65 Men c|225-249 65 Hurt c|22-44 79 Stock r|3-44 93 Next mo. r|3-44 106 Est. in r|3-44 120 Est. out r|3-44 134 Year net r|3-44 148 Year in r|3-44 161 Year out r',
    342: '160-197 33 Snow r|54-55 49 _|54-55 64 _|30-54 49 Castle r|30-54 64 Goods r|91-117 108 Rice c|138-164 108 Horse c|181-207 108 Guns c|46-71 124 Flow r|46-71 140 Rise r|46-71 156 Price r',
    357: '8-103 14 Corps_Unit L|92-130 55 Move l|92-117 70 Rice l|163-201 55 Officers l 204|163-201 70 Men l|15-43 125 Supply l|7-32 141 Gold l|7-32 157 Horse l 34|74-99 141 Men l|74-99 157 Guns l',
    359: '8-102 14 Development_Unit L|96-145 55 Period l|96-133 70 Castle l', 361: '8-102 14 Construction_Unit L|96-145 55 Period l|96-133 70 Castle l',
    363: BATTLE, 364: BATTLE, 365: BATTLE, 368: '200-235 27 Facing c|' + FORM, 3246: FORM,
    502: '84-108 15 Name l|84-108 30 _|84-108 45 Era l|84-108 60 Parent r 81|' + stats(ROW, 79), 506: '84-108 15 Name l|84-108 30 Born l|84-108 45 Life l|84-108 60 Parent r 81|140-153 30 _|133-147 45 _|' + stats(ROW, 79),
    527: OFFICER + '|' + stats(ROW, 105), 535: '96-128 56 Pres. l|170-202 56 Prov. l|96-128 75 Cast. l|170-202 75 Ofcrs l', 537: stats((81, 120, 159, 198), 79) + '|' + '|'.join(f'{x}-{x + 12} 96 {t} l' for x, t in zip((81, 120, 159, 198), ('INF', 'CAV', 'GUN', 'NAV')))}
def panel(i):
    s = Pic(i, 256, 8, 369 if i == 3246 else None); L = []
    for d in PANEL[i].split('|'):
        d = d.split(); x0, x1 = map(int, d[0].split('-')); yc = int(d[1]); lim = int(d[-1]) if d[-1].isdigit() and len(d) > 3 else None; d = d[:-1] if lim is not None else d
        al = d[-1] if len(d) > 3 else 'l'; t = ' '.join(d[2:-1] if len(d) > 3 else d[2:]).replace('_', ' ' if len(d[2]) > 1 else ''); L.append((x0, x1, yc, t, al, lim))
    for x0, x1, yc, t, al, lim in L: big = al == 'L' or i in (307, 535) or t in ('Facing', 'Formation') or yc == 109 and t in ('Attack', 'Defend'); s.erase((x0 - 1, max(0, yc - 7 - 2 * big), x1 + 1, min(192, yc + 7 + 2 * big)))
    for x0, x1, yc, t, al, lim in L:
        if not t: continue
        box = [s.old[y * 256 + x] for y in range(max(0, yc - 6), min(192, yc + 6)) for x in range(x0, x1)]; top = max(lum(s.P[c]) for c in box); br = [c for c in box if lum(s.P[c]) > .82 * top]
        fill = max(sorted(set(br)), key=br.count); edge = min(set(box), key=lambda c: (lum(s.P[c]), c)); big = al == 'L' or i in (307, 535) or t in ('Facing', 'Formation') or yc == 109 and t in ('Attack', 'Defend')
        lo, hi = (min(x0, lim), x1) if lim is not None and al == 'r' else (max(0, x0 - 8) if al == 'r' else x0, max(x1 + 2, lim or 0)); f = 'small' if t.isupper() and len(t) == 3 else 'mid' if al == 'm' else 'pix2' if t == 'Defend' else 'pix' if big else 'game'
        if al == 'L': hi = 250
        w = ink(t, f)[0]
        if w > hi - lo:
            f = fit(t, hi - lo, ('mid',) if f != 'small' else (f,), i); w = ink(t, f)[0]
        s.stamp({'l': lo, 'L': lo, 'r': x1 - w, 'c': (lo + hi - w + 1) // 2, 'm': (lo + hi - w) // 2 - 1}[al] - 2 * (f == 'small'), yc - CAP[f.rstrip('123')] // 2 - (f == 'small'), t, f, fill, edge)
    return s
# ---------------------------------------------------------------- single pictures
def soft(size, t, h, name='NotoSerif-CondensedBlack.ttf'):
    """mask of the text with soft edges, letters as high as fit into h px and size[0]; -> list of rows 0-255"""
    import fonts
    from PIL import ImageDraw, ImageFont
    k = 4
    for z in range(h * 2 * k, 8, -1):
        f = ImageFont.truetype(fonts.find(name), z); b = f.getbbox(t)
        if b[2] - b[0] <= (size[0] - 4) * k and b[3] - b[1] <= h * k: break
    m = Image.new('L', (size[0] * k, size[1] * k)); ImageDraw.Draw(m).text(((m.width - b[2] - b[0]) / 2, (m.height - b[3] - b[1]) / 2), t, 255, font=f); return m.resize(size, Image.BOX)
def grown(m, r):
    from PIL import ImageChops
    o = m
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            if a * a + b * b <= r * r + 1: o = ImageChops.lighter(o, ImageChops.offset(m, a, b))
    return o
def letters(s, box, t, h, top, low, edge, glow=None, r=1):
    """smooth lettering in the middle of box: gradient top -> low, edge (r px), glow around it; transparent ground (0) stays where nothing is drawn"""
    x0, y0, x1, y1 = box; size = x1 - x0, y1 - y0; m = soft(size, t, h); e = grown(m, r); g = grown(m, r + 2) if glow else None; memo = {}
    a, b, c = m.load(), e.load(), g and g.load()
    for y in range(size[1]):
        k = min(1, max(0, (y - (size[1] - h) / 2) / h)); f = [u + (v - u) * k for u, v in zip(top, low)]
        for x in range(size[0]):
            at = (y0 + y) * s.w + x0 + x; old = s.p[at]; col = None if old == 0 else s.P[old]
            for lay, colr in ((c, glow), (b, edge), (a, f)):
                if lay is None or not lay[x, y]: continue
                v = lay[x, y] / 255
                if col is None: col = tuple(colr) if v > .45 else None
                else: col = tuple(p + (q - p) * v for p, q in zip(col, colr))
            if col is not None and (old == 0 or tuple(col) != s.P[old]):
                key = tuple(round(q) for q in col)
                if key not in memo: memo[key] = s.near(key)
                s.p[at] = memo[key]
SEASON = {161: ('Spring', (250, 150, 60), (200, 50, 30)), 163: ('Summer', (250, 190, 70), (190, 90, 20)), 165: ('Autumn', (250, 190, 60), (200, 100, 20)), 167: ('Winter', (190, 210, 240), (110, 130, 190))}
def season(i): s = Pic(i, 128, 8); t, a, b = SEASON[i]; s.erase((22, 3, 58, 30)); s.old2 = s.p[:]; letters(s, (6, 4, 74, 29), t, 17, a, b, (255, 255, 255), (255, 255, 255)); return s
def victory(i): s = Pic(i, 128, 8); s.clear((0, 0, 128, 34)); letters(s, (0, 0, 80, 34), 'Victory', 20, (255, 235, 130), (200, 130, 20), (65, 0, 0), (255, 255, 255)); return s
def troops(i):
    s = Pic(i, 128, 8); W, Y, K = s.near((235, 235, 235)), s.near((235, 215, 60)), s.near((8, 0, 0))
    for box in ((4, 43, 60, 63), (68, 43, 126, 63), (4, 107, 60, 127), (68, 107, 126, 127), (0, 128, 80, 147), (0, 150, 80, 171)): s.clear(box)
    for t, cx, y, dy in (('Infantry', 28, 47, 88), ('Cavalry', 92, 47, 88), ('Guns', 28, 111, 47), ('M. Guns', 92, 111, 47)):
        f = fit(t, 38, ('pix', 'pix1', 'pix2', 'pix3'), i); w = ink(t, f)[0]; s.stamp(cx - w // 2, y, t, f, W, K); s.stamp(cx - (8 if cx < 64 else 32) - w // 2, y + dy, t, f, Y, K)
    return s
def marks(i):
    s = Pic(i, 256, 4)
    if i == 371:
        g = [c for y in range(2, 18) for c in s.old[y * 256 + 142:y * 256 + 158]]; g = max(set(g), key=g.count); s.clear((163, 3, 177, 17), g); s.stamp(165, 6, 'No', 'mid', 14, 1)
        s.clear((200, 22, 232, 40)); s.stamp(216 - ink('Facing', 'pix')[0] // 2, 27, 'Facing', 'pix', 14, 1); return s
    for t, x in (('Attack', 24), ('Defend', 72)): s.clear((x - 20, 0, x + 21, 21)); s.stamp(59 if x > 50 else x - ink(t, 'pix')[0] // 2, 6, t, 'pix2' if x > 50 else 'pix', [15, 15, 15, 14, 14, 13, 13, 12, 12], 1)
    v = [c for y in range(10) for c in s.old[y * 256 + 224:y * 256 + 252] if c]; s.clear((224, 0, 254, 12)); s.stamp(228, 1, 'Idle', 'game', max(set(v), key=v.count), None)
    for t, x in (('CNF', 26), ('TAU', 42)): s.clear((x - 1, 32, x + 14, 48)); s.stamp(x + 1, 37, t, 'small', 10, 1)
    return s
def press(i):
    s = Pic(i, 216, 4, 288); s.clear((0, 0, 216, 40))
    for t, y in (('Press the START button', 4), ('or touch the lower screen', 24)): s.stamp((216 - ink(t, 'pix')[0]) // 2, y, t, 'pix', FILL, 1)
    return s
def koei(i): s = Pic(i, 256, 4); s.clear((0, 0, 160, 24)); s.stamp(4, 4, 'KOEI Co., Ltd.', 'pix', 15, 1); return s
class Mapped(Pic):
    """8-bit picture behind a tile map: drawn on the screen, written back into its tiles"""
    def __init__(s, i, mp, pal):
        s.i, s.w, s.b = i, 256, 8; m = struct.unpack(f'<{pics.size(mp) // 2}H', pics.data(mp)); s.h = len(m) // 32 * 8; s.P = pics.pal(pal); d = pics.data(i); s.p = bytearray(256 * s.h); s.at = {}
        for k, v in enumerate(m):
            assert not v & 0xc00 or not v & 1023
            for y in range(8): s.p[(k // 32 * 8 + y) * 256 + k % 32 * 8:][:0]; s.p[(k // 32 * 8 + y) * 256 + k % 32 * 8:(k // 32 * 8 + y) * 256 + k % 32 * 8 + 8] = d[(v & 1023) * 64 + y * 8:(v & 1023) * 64 + y * 8 + 8].ljust(8, b'\0')
            s.at.setdefault(v & 1023, []).append(k)
        s.old = bytes(s.p); s.free = [k for v, L in s.at.items() if len(L) == 1 and (v + 1) * 64 <= len(d) for k in L]
    def bytes(s):
        d = bytearray(pics.data(s.i))
        for v, L in s.at.items():
            t = [b''.join(bytes(s.p[(k // 32 * 8 + y) * 256 + k % 32 * 8:(k // 32 * 8 + y) * 256 + k % 32 * 8 + 8]) for y in range(8)) for k in L]
            if (v + 1) * 64 <= len(d): assert len(set(t)) == 1, 'tile used twice'; d[v * 64:v * 64 + 64] = t[0]
        return bytes(d)
def the_end(i):
    s = Mapped(i, 3240, 3239); xs = [k % 32 * 8 for k in s.free]; ys = [k // 32 * 8 for k in s.free]; box = min(xs), min(ys), max(xs) + 8, max(ys) + 8; s.clear(box); letters(s, box, 'End', 26, (255, 255, 255), (225, 225, 225), (0, 0, 0), None, 2); return s
def tutorial(i):
    import tutshots; return tutshots.shot(i)      # screenshots of the tutorial: tools/tutshots.py; 606, 622, 660, 662 have no lettering
ONE = {**{i: season for i in SEASON}, 180: victory, 319: troops, 371: marks, 373: marks, 287: press, 3241: koei, 3238: the_end}
JOBS = {**ONE, **{i: menu for i in (*MENU, *WIDE)}, **{i: lines for i in LINES}, **{i: head for i in HEAD}, 296: scen, 297: scen, 28: yesno, 32: tag, 346: tag, **{i: panel for i in PANEL}, **{i: tutorial for i in range(540, 667, 2) if i not in (606, 622, 660, 662)}}
def one(i):
    try: return JOBS[i](i).bytes()
    except SystemExit as e: raise RuntimeError(e) from None      # a worker that exits would leave the pool waiting for ever
def put(f):
    """romfile.bin with the English pictures"""
    f = bytearray(f); assert bytes(f) == pics.F, 'romfile.bin is not the one in work/'
    import multiprocessing      # 8 at a time: a build takes seconds instead of most of a minute
    with multiprocessing.get_context('fork').Pool(min(8, max(1, (os.cpu_count() or 2) // 2))) as pool: done = pool.map(one, JOBS, chunksize=4)
    for i, b in zip(JOBS, done): assert len(b) == pics.size(i); f[pics.off(i):pics.off(i) + len(b)] = b
    return bytes(f)
if __name__ == '__main__':
    os.makedirs(R + '/work/gfx/en', exist_ok=True)
    for i in map(int, sys.argv[1:]) if sys.argv[1:] else JOBS:
        s = JOBS[i](i); a, b = s.image(s.old), s.image(); o = Image.new('RGB', (s.w, s.h * 2 + 2), (255, 0, 255)); o.paste(a, (0, 0)); o.paste(b, (0, s.h + 2)); o.save(R + f'/work/gfx/en/{i}.png')
    print(len(JOBS), 'pictures')
