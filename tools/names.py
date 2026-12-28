"""Names: the records in the ROM keep their Japanese, the text drawer shows English (tools/namedict.py). Same records and same tl/names as the PS1 game.

SCES00-10.NB8 (one per scenario): 900 officers of 0x50 (family [9] at 0, given [9] at 9), castles. SCEF00: provinces, treasures, court titles, offices. arm9: branch castle sites.
tl/names/officers.json: {"id", "en": [family, given]}, "sN": the same for scenario N where the Japanese differs, "full" / third item: whole name when it is not "family given"
("parts": true = the parts still count alone). Other tables: {"id", "en", "sN"?, "full"? = long form, not used, "short"? = not used}. Rows without "en" stay Japanese.
names.py = counts and names without English; names.py find TEXT..."""
import collections, json, os, struct, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OFFICERS, OFFICER_SIZE = 900, 0x50
TABLES = {'castles': ('SCES', 0x139a0, 0x5e, 160, 13), 'sites': ('ARM9', 0x02134274, 8, 240, None), 'provinces': ('SCEF', 0x3c28, 0x0f, 40, 9),
          'treasures': ('SCEF', 0x1518, 0x14, 350, 13), 'courttitles': ('SCEF', 0x3070, 0x0c, 250, 11), 'offices': ('SCEF', 0x3e80, 0x0e, 40, 13)}
PLACE_SUFFIXES = (' Castle', ' Fort', ' Hall')
NOT_ALONE = {'政治', '忠義', '本城', '留守', '田原'}    # name parts that are also common words: only inside a full name
ALONE_OK = {'泪'}                                      # one-kanji names that are never part of a word
LABELS = {'独立勢力': 'Independent', '門徒衆': 'Ikko'}      # battle header: copied to a 10-byte field, so the Japanese stays there and is swapped while drawing
def load(name): return json.load(open(f'{R}/tl/names/{name}.json', encoding='utf-8'))
def field(b): return b.split(b'\0')[0].decode('cp932')
def by_scenario(names):
    top = collections.Counter(names).most_common(1)[0][0]; return top, {k: n for k, n in enumerate(names) if n != top}
class Names:
    """sces: the 11 files, scef: SCEF00, arm9: clean main code"""
    def __init__(self, sces, scef, arm9):
        self.sces, self.src = sces, {'SCES': sces, 'SCEF': [scef], 'ARM9': [arm9]}; self.rows = {n: load(n) for n in ('officers', *TABLES)}
        self.jp = [by_scenario([(field(d[o:o + 9]), field(d[o + 9:o + 18])) for d in sces]) for o in range(0, OFFICERS * OFFICER_SIZE, OFFICER_SIZE)]
    def table(self, name):
        src, off, size, n, fl = TABLES[name]; ds = self.src[src]
        if src == 'ARM9':
            a = ds[0]; ps = [struct.unpack_from('<I', a, off - 0x2000000 + size * i + 4)[0] - 0x2000000 for i in range(n)]; return [(field(a[p:p + 24]), {}) for p in ps]
        return [by_scenario([field(d[off + size * i:off + size * i + fl]) for d in ds]) for i in range(n)]
    def officer_rows(self):
        """(japanese (family, given), english [family, given], whole name or None, parts count alone)"""
        for r in self.rows['officers']:
            top, diff = self.jp[r['id']]; parts = r.get('parts')
            yield top, r['en'][:2], r.get('full'), parts
            for k, n in sorted(diff.items()):
                e = r[f's{k}']; yield n, e[:2], e[2] if len(e) > 2 else None, parts
    def pairs(self):
        """({japanese: english}, family names, given names, [names without English])"""
        assert [r['id'] for r in self.rows['officers']] == list(range(OFFICERS)); cand = {}; fam, giv, missing = set(), set(), []
        def add(j, e, tier):
            assert e.isascii(), e
            if j and e.strip(): cand.setdefault(j, {}).setdefault(tier, collections.Counter())[e] += 1
        for (f, g), (ef, eg), full, parts in self.officer_rows():
            add(f + g, full or f'{ef} {eg}'.strip(), 0)
            if not full: fam.add(f); giv.add(g)
            if not full or parts: add(f, ef, 1); add(g, eg, 1)
        places = set()
        for name in TABLES:
            rows = {r['id']: r for r in self.rows[name]}
            for i, (top, diff) in enumerate(self.table(name)):
                for k, j in [('en', top)] + [(f's{k}', j) for k, j in sorted(diff.items())]:
                    e = rows.get(i, {}).get(k)
                    if j and e: add(j, e, 0)
                    elif j: missing.append(f'{name} {i} {k} {j}')
                    if len(j) == 1 and name in ('castles', 'sites'): places.add(j)
        out = {}
        for j, tiers in cand.items():
            c = tiers[min(tiers)].most_common(); assert min(tiers) or len(c) == 1, f'conflict {j}: {c}'; out[j] = c[0][0]
        for j in places:        # one-kanji places match only as a whole line, or with their (English) suffix
            if j in out: out.update({j + s: out[j] + s for s in PLACE_SUFFIXES})
        out.update({f + ' ': out[f] + ' ' for f in fam if len(f) == 1 and f in out})      # one-kanji family names in front of a name in letters (princesses, tools/genames.py)
        out.update(LABELS); return out, fam - {''}, giv - {''}, missing
def from_rom(rom, arm9): return Names([rom.getFileByName(f'files/SCES{i:02}.NB8') for i in range(11)], rom.getFileByName('files/SCEF00.NB8'), arm9)
def from_work():
    rd = lambda p: open(f'{R}/work/{p}', 'rb').read(); return Names([rd(f'fs/SCES{i:02}.NB8') for i in range(11)], rd('fs/SCEF00.NB8'), rd('arm9.bin'))
if __name__ == '__main__':
    p, fam, giv, missing = from_work().pairs()
    if sys.argv[1:2] == ['find']: print('\n'.join(f'{j} = {e}' for j, e in p.items() if any(t in j or t in e for t in sys.argv[2:])))
    else: print(len(p), 'names;', len(missing), 'without English:', *missing, sep='\n  ')
