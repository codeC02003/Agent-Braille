"""Blind decoder: Skia picture (.skp) -> visible objects. No DOM, AX tree or pixels."""
import struct, io, hashlib
from fontTools.ttLib import TTFont
_cache={}
def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def fl(b,o,n): return struct.unpack_from(f'<{n}f',b,o)
def find(b,tag,start):
    i=b.find(tag[::-1],start)
    if i<0: raise ValueError(f'missing {tag}')
    return i
def fonts(b,start,end):
    """Embedded sfnt fonts in order -> [(glyph->char, ambiguous glyphs)]"""
    out=[];o=start
    while True:
        c=[i for i in (b.find(m,o,end) for m in (b'\0\1\0\0',b'true',b'OTTO')) if i>=0]
        if not c: return out
        i=min(c); n=struct.unpack_from('>H',b,i+4)[0]; size=0
        if 4<=n<=64:
            recs=[struct.unpack_from('>4sIII',b,i+12+16*k) for k in range(n)]
            if all(all(32<=x<127 for x in r[0]) for r in recs): size=max(r[2]+r[3] for r in recs)
        if not size or i+size>end: o=i+1; continue
        raw=b[i:i+size]; h=hashlib.sha1(raw).digest()
        if h not in _cache:
            f=TTFont(io.BytesIO(raw)); m={}
            for cp,name in f.getBestCmap().items(): m.setdefault(f.getGlyphID(name),[]).append(cp)
            _cache[h]=({g:chr(min(v)) for g,v in m.items()},{g for g,v in m.items() if len(v)>1})
        out.append(_cache[h]); o=i+size
def decode(b):
    r=find(b,b'read',0); n=u32(b,r+4); ops=b[r+8:r+8+n]; p=r+8+n
    buf=find(b,b'aray',p); 
    a=b.find(b' tnp',buf); paints=[]
    if a>=0:
        o=a+8
        for _ in range(u32(b,a+4)):
            width=fl(b,o,1)[0]; col=tuple(round(max(0,min(1,v))*255) for v in fl(b,o+8,4)); packed=u32(b,o+24)
            paints.append((col,(packed>>20)&3,width)); o+=28
    faces=fonts(b,p,buf); blobs=[]; flags=[]
    a=b.find(b'bolb',buf)
    if a>=0:
        if paints and o!=a: flags.append('paint-layout-mismatch')
        o=a+8
        for _ in range(u32(b,a+4)):
            bounds=fl(b,o,4); o+=16; text=''; size=None
            while True:
                cnt=u32(b,o); o+=4
                if not cnt: break
                pos=u32(b,o); o+=12
                size=b[o+2]; face=u32(b,o+4); o+=8
                k=u32(b,o); gl=struct.unpack_from(f'<{cnt}H',b,o+4); o+=4+(k+3&~3)
                k=u32(b,o); o+=4+(k+3&~3)
                m,amb=faces[face-1]
                for g in gl:
                    if g not in m: flags.append(f'unmapped-glyph:{g}')
                    elif g in amb: flags.append(f'ambiguous-glyph:{g}={m[g]!r}')
                    text+=m.get(g,'\ufffd')
            blobs.append((text,bounds,size))
    objs=[]; o=0; tx=ty=0.; st=[]
    while o<len(ops):
        w=u32(ops,o); op,sz=w>>24,w&0xffffff
        q=o+4
        if sz==0xffffff: sz=u32(ops,q); q+=4
        if sz<4: raise ValueError(f'bad op at {o}')
        if op==30: st.append((tx,ty))
        elif op==28: tx,ty=st.pop() if st else (0.,0.)
        elif op==35: dx,dy=fl(ops,q,2); tx+=dx; ty+=dy
        elif op in(21,22):
            pi=u32(ops,q); l,t,rr,bb=fl(ops,q+4,4); col,style,_=paints[pi-1]
            box=(l+tx,t+ty,rr-l,bb-t)
            same=next((x for x in objs if x['kind']=='rect' and all(abs(i-j)<=1 for i,j in zip(x['box'],box))),None)
            if same: same['style']+=((col,style),)
            elif col[3]: objs.append(dict(kind='rect',x=box[0],y=box[1],w=box[2],h=box[3],box=box,text=None,round=op==22,style=((col,style),)))
        elif op==40: # ring between two rounded rects: treat as a stroke
            l,t,rr,bb=fl(ops,q+4,4); box=(l+tx,t+ty,rr-l,bb-t); e=((paints[u32(ops,q)-1][0],1),)
            same=next((x for x in objs if x['kind']=='rect' and all(abs(i-j)<=1 for i,j in zip(x['box'],box))),None)
            if same: same['style']+=e
            else: objs.append(dict(kind='rect',x=box[0],y=box[1],w=box[2],h=box[3],box=box,text=None,round=False,style=e))
        elif op==45:
            pi,bi=u32(ops,q),u32(ops,q+4); x,y=fl(ops,q+8,2); t,bd,size=blobs[bi-1]
            objs.append(dict(kind='text',x=x+tx,y=y+ty,w=bd[2]-bd[0],h=bd[3]-bd[1],text=t,style=(paints[pi-1][0],size)))
        elif op not in(3,4,13): flags.append(f'unhandled-op:{op}')
        o+=sz
    return objs,flags
