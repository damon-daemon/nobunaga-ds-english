"""Runs the message lookup 0x0205fcd0 of a built ROM for every message (blocks at the places patch.py gives them, stale read position before each call) and compares the first bytes with MESSAGE.NB8.
Needs unicorn: .venv/bin/python tools/loadtest.py [ROM]"""
import struct, sys
import ndspy.rom
from unicorn import *; from unicorn.arm_const import *
import patch
r = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1] if len(sys.argv) > 1 else 'build/nobunaga_ds_en.nds'); m = r.loadArm9(); a = bytes(m.sections[0].data); msg = bytes(r.files[r.filenames.idOf(patch.msgfile.NAME)])
u32 = lambda x: struct.unpack_from('<I', a, x - patch.B)[0]
TABLE, BASE, LAST = 0x0213a190, patch.MSGBUF_OLD, 0x3f; dist = u32(patch.B0_SIZE); off = [u32(TABLE + 4 * i) for i in range(LAST + 2)]
u = Uc(UC_ARCH_ARM, UC_MODE_ARM); u.mem_map(patch.B, 0x400000); u.mem_write(patch.B, a); u.mem_write(0x021a11b8, struct.pack('<I', dist))
arena = u32(patch.ARENA); n = bad = 0
for b in range(LAST + 1):
    d = msg[off[b]:off[b + 1]]; at = BASE + (dist if b else 0); u.mem_write(at, d); u.mem_write(0x021a11ac, struct.pack('<I', b)); count = d[0] | d[1] << 8
    assert at + len(d) <= (arena if b else BASE + patch.MSGBUF_LEN - patch.namedict.CAP), b
    for i in range(count):
        u.mem_write(0x021a11c0, struct.pack('<I', 0x00c5a5a5)); u.reg_write(UC_ARM_REG_R0, b * 1000 + i); u.reg_write(UC_ARM_REG_SP, 0x023ff000); u.reg_write(UC_ARM_REG_LR, 0x023f0000)
        u.emu_start(0x0205fcd0, 0x023f0000, count=1000); pos = struct.unpack('<I', u.mem_read(0x021a11c0, 4))[0]; want = struct.unpack_from('<H', d, 2 * i + 2)[0]; n += 1
        bad += BASE + pos != at + want or bytes(u.mem_read(BASE + pos, 4)) != (d + b'\0' * 4)[want:want + 4]
print(n - bad, 'of', n, 'messages found; block 0 at', hex(BASE), 'others at', hex(BASE + dist)); sys.exit(bad > 0)
