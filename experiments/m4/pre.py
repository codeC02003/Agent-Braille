import sys,glob,collections;sys.path.insert(0,'../m1')
from decode import decode,find,u32
for f in sorted(glob.glob(sys.argv[1]+'/*.skp')):
    b=open(f,'rb').read();r=find(b,b'read',0);n=u32(b,r+4);ops=b[r+8:r+8+n];o=0;h=collections.Counter()
    while o<n: w=u32(ops,o);h[w>>24]+=1;o+=w&0xffffff
    print(f[-11:],len(b),'B ops',dict(h),'PNG' if b'\x89PNG' in b else 'no-png',end=' ')
    try: print('texts',[x['text'] for x in decode(b)[0] if x['text']],end='; ')
    except Exception as e: print('decode-error',e,end='; ')
