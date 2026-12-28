"""Build build/nobunaga_ds_en.nds + .xdelta from tl/.  build.py [--jp | --ruler ID...]
--jp: no English, only checks that everything is written back byte-identical.  --ruler: writes build/ruler.nds, where every segment of these messages is a
long numbered text (1 = the first word, 2...): read off how much a box shows."""
import hashlib, os, struct, subprocess, sys
import ndspy.rom
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R)
if not os.path.exists('work/picuse.txt'):      # first build: files of the ROM and the list of picture calls, read by the modules below
    for t in ('extract', 'picuse'): subprocess.run([sys.executable, f'tools/{t}.py'], check=True)
import draw, msgfile, names, patch, pics, progstr, tl
SHA1 = '39c7a91572d3ab8c541a76e3493b4f08597ba627'; OUT = R + '/build/nobunaga_ds_en'
TITLE = "Nobunaga's Ambition DS\nKOEI"      # DS menu, all six languages
def crc16(d):
    c = 0xffff
    for b in d:
        c ^= b
        for _ in range(8): c = c >> 1 ^ (0xa001 if c & 1 else 0)
    return c
def banner(b):
    b = bytearray(b); assert b[:2] == b'\1\0' and struct.unpack_from('<H', b, 2)[0] == crc16(b[0x20:0x840]), 'unexpected banner'
    b[0x240:0x840] = TITLE.encode('utf-16le').ljust(256, b'\0') * 6; struct.pack_into('<H', b, 2, crc16(b[0x20:0x840])); return bytes(b)
def main():
    raw = open(R + '/nobunaga_ds.nds', 'rb').read(); assert hashlib.sha1(raw).hexdigest() == SHA1, 'unexpected ROM'
    rom = ndspy.rom.NintendoDSRom(raw); arm9 = bytearray(rom.arm9); fid = rom.filenames.idOf(msgfile.NAME); msg = rom.files[fid]
    clean = msg, msgfile.table(arm9); blocks = msgfile.parse(msg, arm9)
    assert msgfile.build(blocks, clean) == clean and bytes(rom.loadArm9().save()) == bytes(rom.arm9), 'round trip'
    if '--jp' in sys.argv: print('byte-identical: messages, block table, arm9'); return
    rul = [int(x) for x in sys.argv[sys.argv.index('--ruler') + 1:]] if '--ruler' in sys.argv else []
    tls = {b: tl.parse_tl(tl.tl_path(b)) for b in range(msgfile.NBLOCKS)}; jp = {b: tl.jp_block(blocks, b) for b in {i // 1000 for i in rul}}
    for i in rul: tls[i // 1000].update({k: ' '.join(f'word{n}' for n in range(1, 50)) for k in jp[i // 1000] if k[0] == i})
    done, errs = tl.english_entries(blocks, tls)
    if errs: sys.exit('tl/msg:\n' + '\n'.join(errs))
    rom.files[fid], offs = msgfile.build(blocks, clean); msgfile.set_table(arm9, offs)
    pairs = names.from_rom(rom, arm9).pairs(); images = progstr.from_rom(rom, arm9)
    ovl = {t: bytearray(d) for t, (_, d) in images.items() if t != 'A9'}; extra = patch.apply(arm9, blocks, pairs, images, ovl, progstr.load()); patch.put(rom, arm9, extra, ovl)
    pid = next(k for k, d in enumerate(rom.files) if len(d) == len(pics.F) and d == pics.F); rom.files[pid] = draw.put(rom.files[pid])
    rom.iconBanner = banner(rom.iconBanner); os.makedirs(R + '/build', exist_ok=True)
    if rul: open(R + '/build/ruler.nds', 'wb').write(rom.save()); print('build/ruler.nds:', rul); return
    open(OUT + '.nds', 'wb').write(rom.save())
    subprocess.run(['xdelta3', '-f', '-e', '-9', '-S', 'djw', '-B', str(1 << 27), '-s', R + '/nobunaga_ds.nds', OUT + '.nds', OUT + '.xdelta'], check=True)
    print(f'{done} message segments in English; {len(pairs[0])} names; program strings {dict(extra[2])}; {len(draw.JOBS)} pictures; added memory {len(extra[0])} + {extra[1]} bytes; MESSAGE.NB8 {len(msg)} -> {offs[-1]}; ROM {os.path.getsize(OUT + ".nds")}; patch {os.path.getsize(OUT + ".xdelta")}')
if __name__ == '__main__': main()
