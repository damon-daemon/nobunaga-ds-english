"""missed.py : Japanese strings that a pointer points to but progstr does not know (they stand directly behind data that is not text: then add them to progstr.MORE). Only strings with 2 or more Japanese characters."""
import sys,os,re,glob,struct; sys.path.insert(0,'tools'); import progstr
def walk(x):
    if hasattr(x,'key'): yield x
    elif isinstance(x,dict):
        for v in x.values(): yield from walk(v)
    elif isinstance(x,(list,tuple)):
        for v in x: yield from walk(v)
known={s.key for s in walk(progstr.from_work())}; im={'A9':(0x2000000,open('work/arm9.bin','rb').read())}
for p in glob.glob('work/ov/*.bin'): im[p[-15:-13]]=(int(p[-12:-4],16),open(p,'rb').read())
for t,(b,d) in sorted(im.items()):
    ptr={struct.unpack_from('<I',d,i)[0] for i in range(0,len(d)-3,4)}
    for a in sorted(ptr):
        i=a-b
        if not 0<=i<len(d) or a&3 or f'{t}:{a:08x}' in known: continue
        s=d[i:d.find(b'\0',i)]
        if not 2<=len(s)<=200: continue
        try: u=s.decode('cp932')
        except UnicodeDecodeError: continue
        if re.fullmatch(r'[\r\n\x1b -~\u3000-\u30fe\u4e00-\u9fff\uff01-\uff9f]+',u) and len(re.findall('[\u3041-\u30fe\u4e00-\u9fff\uff66-\uff9d]',u)) > 1: print(t,f'{a:08x}',repr(u[:50]), 'before', d[i-4:i].hex())
