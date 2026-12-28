"""ROM -> work/arm9.bin, work/ov/NN_ADDRESS.bin (16 overlays), work/fs/ (files). Nothing is compressed. extract.py"""
import hashlib, os
import ndspy.rom
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SHA1 = '39c7a91572d3ab8c541a76e3493b4f08597ba627'
raw = open(R + '/nobunaga_ds.nds', 'rb').read(); assert hashlib.sha1(raw).hexdigest() == SHA1, 'unexpected ROM'
r = ndspy.rom.NintendoDSRom(raw)
for d in ('ov', 'fs'): os.makedirs(f'{R}/work/{d}', exist_ok=True)
open(R + '/work/arm9.bin', 'wb').write(bytes(r.arm9))
for i, o in r.loadArm9Overlays().items(): open(f'{R}/work/ov/{i:02d}_{o.ramAddress:08x}.bin', 'wb').write(bytes(o.data))
for i, f in enumerate(r.files):
    k = r.filenames.filenameOf(i)
    if k: open(f'{R}/work/fs/' + k.split('/')[-1], 'wb').write(bytes(f))
