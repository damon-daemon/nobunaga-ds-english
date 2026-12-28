"""Strings that progstr moves although the code indexes from them or copies them as data (= base of a packed table)."""
import sys;sys.path.insert(0,'tools')
import progstr as P,re
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
im,ss=P.from_work();en,_=P.english(ss,P.load())
tb=lambda s:any(s.img.tag==t and b<=s.a<b+k*n for t,b,k,n in P.TABLES)
for s in ss:
    hits=set()
    for q,r in s.refs:
        i=im[q]
        for ld in i.loads.get(r,[]):
            reg='r%d'%(i.u32(ld)>>12&15);reg={'r12':'ip','r14':'lr','r9':'sb','r10':'sl','r11':'fp'}.get(reg,reg)
            for a in range(ld+4,ld+64,4):
                x=next(md.disasm(i.data[a-i.base:a-i.base+4],a),None)
                if not x or x.mnemonic in('b','bx','pop'):break
                ops=[o.strip() for o in x.op_str.replace('[',',').replace(']',',').split(',') if o.strip()]
                m=x.mnemonic
                src=ops if m.startswith('str') or m.startswith('cmp') else ops[1:]
                if reg in src:
                    if m.startswith(('mla','ldm','ldr')) or (m.startswith('add') and len(ops)>2 and any(re.fullmatch(r'r\d+|ip|lr|sb|sl|fp',o) for o in ops[1:] if o!=reg)):hits.add(f'{q}:{a:08x} {m} {x.op_str}')
                if m.startswith('bl'):
                    if reg in('r0','r1','r2','r3','ip','lr'):break
                elif ops and ops[0]==reg and not m.startswith(('str','cmp')):break
    if hits:print(s.key,'TABLE' if tb(s) else 'debug' if s.debug else 'EN '+repr(en[s.key]) if s.key in en else 'JP',repr(s.jp),s.img.data[s.a-s.img.base:s.a-s.img.base+24].decode('cp932','replace').replace('\0','.'),sorted(hits)[:2],sep=' | ')
