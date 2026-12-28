"""Biographies: lines in the DS box (216 px, exact word wrap of patch.WRAP, names expanded) and total width."""
import sys;sys.path.insert(0,'tools')
import tl,patch,re
a=bytearray(open('work/arm9.bin','rb').read());patch.glyph_bang(a);W=patch.prop_font(a)
def adv(s,i):
    c=s[i]
    if c!=' ':return W[ord(c)] if ord(c)<128 else 6
    p=s[i-1] if i else '';n=s[i+1:i+2];return 6 if p==' ' or n==' ' or n.isdigit() else 4
def wrap(s,left=20,right=236):
    x=left;n=1;i=0
    while i<len(s):
        if s[i]==' ':
            j=s.find(' ',i+1);j=len(s) if j<0 else j
            if x+4+sum(W[ord(c)] if ord(c)<128 else 6 for c in s[i+1:j])>right:n+=1;x=left;i+=1;continue
        x+=adv(s,i);i+=1
    return n
from collections import Counter
C=Counter();mn=[9999]*9;mx=[0]*9
for b in range(64):
    for k,en in tl.parse_tl(tl.tl_path(b)).items():
        if not tl.is_bio(k[0]):continue
        en=str(en);n=wrap(en);w=sum(adv(en,i) for i in range(len(en)));C[n]+=1;mn[n]=min(mn[n],w);mx[n]=max(mx[n],w)
        if '{' in en or n>5:print(k,n,w,en[:300])
for n in sorted(C):print(n,'lines',C[n],'total px',mn[n],mx[n])
