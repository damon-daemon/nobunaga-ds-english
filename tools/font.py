"""Game font: arm9 0x020ecfd0, 36 bytes per glyph = 12 x 12, 2 bits per pixel. Text is turned into u16 glyph numbers first (0xfff2 = end, 0xfff3 = new line). font.py [FIRST] -> work/font.png (900 glyphs)"""
import os, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FONT = 0x020ecfd0
def glyph(a, n):
    o = FONT - 0x2000000 + 36 * n; g = a[o:o + 36]
    # 3 bytes per row, leftmost pixel in the high bits
    im = Image.new('L', (12, 12))
    for y in range(12):
        for x in range(12):
            v = LAY(g, x, y); im.putpixel((x, y), v * 85)
    return im
def row(g, x, y): b = g[y * 3 + x // 4]; return b >> (2 * (x % 4)) & 3
def rowm(g, x, y): b = g[y * 3 + x // 4]; return b >> (6 - 2 * (x % 4)) & 3
def col(g, x, y): b = g[x // 4 * 12 + y]; return b >> (2 * (x % 4)) & 3
def colm(g, x, y): b = g[x // 4 * 12 + y]; return b >> (6 - 2 * (x % 4)) & 3
LAY = rowm
def sheet(a, first, n, per=60, z=2):
    im = Image.new('L', (per * 13, (n + per - 1) // per * 13), 60)
    for k in range(n): im.paste(glyph(a, first + k), (k % per * 13, k // per * 13))
    return im.resize((im.width * z, im.height * z), 0)
if __name__ == '__main__':
    a = open(R + '/work/arm9.bin', 'rb').read()
    if sys.argv[1:] == ['layouts']:
        ims = []
        for LAY in (row, rowm, col, colm): ims.append(sheet(a, 1, 120))
        o = Image.new('L', (ims[0].width, sum(i.height + 8 for i in ims))); y = 0
        for i in ims: o.paste(i, (0, y)); y += i.height + 8
        o.save(R + '/work/font.png')
    else: sheet(a, int(sys.argv[1]) if sys.argv[1:] else 0, 900).save(R + '/work/font.png')
