import sys,collections;sys.path.insert(0,'tools')
import progstr as P
im,ss=P.from_work();en,_=P.english(ss,P.load());by={(s.img.tag,s.a):s for s in ss}
bad=collections.defaultdict(list);seen=set();n=0
for t,i in im.items():
    for a in range(i.base,i.end-8,4):
        p,w=i.u32(a),i.u32(a+4)
        if not(0<w&0xffff<=6 and 0x10<=w>>16<=0xa0):continue
        s=by.get((t,p)) or by.get(('A9',p))
        if not s or s.key not in en:continue
        n+=1;px=P.width(en[s.key])[0]
        if px>(w>>16)-1:bad[s.key].append((t,hex(a),w>>16,px))
print(n,'headers')
for k,v in bad.items():
    s=next(s for s in ss if s.key==k);print(k,s.jp,en[k],v[0][3],'column',sorted({x[2] for x in v}),len(v),'of',len(s.refs))
