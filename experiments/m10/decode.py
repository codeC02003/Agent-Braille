"""Sandbox-safe decoder: Skia pictures taken from Chrome's trace -> objects. No DOM, AX tree or pixels.
Differs from m1/decode.py: fonts are looked up by name on this Mac, plus transforms, clips and fractional font sizes."""
import struct,glob,re
from fontTools.ttLib import TTFont,TTCollection
u32=lambda b,o:struct.unpack_from('<I',b,o)[0]
fl=lambda b,o,n:struct.unpack_from(f'<{n}f',b,o)
_idx={};_maps={}
def _index():
    for f in glob.glob('/System/Library/Fonts/**/*.[to]t[fc]',recursive=True)+glob.glob('/Library/Fonts/*.[to]t[fc]'):
        try:
            for x in (TTCollection(f,lazy=True).fonts if f.endswith('c') else [TTFont(f,lazy=True)]):
                n=x['name'].getDebugName(6)
                if n:_idx.setdefault(n,x)
        except Exception: pass
_index()
def gmap(name):
    if name not in _maps:
        f=_idx.get(name) or _idx.get(name.split('-')[0]+'-Regular');m={} # bold/light cuts of a variable font share glyph ids
        if f:
            for cp,g in f.getBestCmap().items():
                g=f.getGlyphID(g);m[g]=min(m.get(g,cp),cp)
        _maps[name]={g:chr(c) for g,c in m.items()} if f else None
    return _maps[name]
def faces(b,s,e):
    i=b.find(b'cfpt',s,e)
    if i<0:return []
    seg=b[i:e];out=[]
    for m in re.finditer(rb'\x06([\x01-\x7f])',seg):
        n=m[1][0];v=seg[m.end():m.end()+n]
        if len(v)==n and re.fullmatch(rb'[ -~]+',v): out.append(v.decode())
    return out
def mul(m,a,b,c,d,e,f):
    A,B,C,D,E,F=m;return(A*a+C*b,B*a+D*b,A*c+C*d,B*c+D*d,A*e+C*f+E,B*e+D*f+F)
def box(m,l,t,r,b):
    p=[(m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5]) for x in(l,r) for y in(t,b)];X=[q[0] for q in p];Y=[q[1] for q in p];return min(X),min(Y),max(X),max(Y)
def cut(c,r): return max(c[0],r[0]),max(c[1],r[1]),min(c[2],r[2]),min(c[3],r[3])
def seen(c,r): return min(c[2],r[2])-max(c[0],r[0])>.4 and min(c[3],r[3])-max(c[1],r[1])>.4 # 1px lines count
def decode(b,m0=(1,0,0,1,0,0),view=(0,0,1000,700)):
    r=b.find(b'daer');n=u32(b,r+4);ops=b[r+8:r+8+n];p=r+8+n;buf=b.find(b'yara',p);flags=[];paints=[];a=b.find(b' tnp',buf)
    if a>=0:
        def walk(k):
            o=a+8;out=[]
            for _ in range(u32(b,a+4)):
                v=fl(b,o+8,4);pk=u32(b,o+24);o+=28;fx=False
                if pk>>24&2: # effects follow as k optional (factory,size,bytes) records
                    fx=True
                    for _ in range(k):
                        i=u32(b,o);o+=4
                        if i:o+=4+(u32(b,o)+3&~3)
                c=[round(max(0,min(1,z))*255) for z in v]
                if c[:2]==[255,255] and c[2] in(253,254):c[2]=255 # our own refresh nudge
                out.append((tuple(c),(pk>>20)&3));
            if b[o:o+4] not in(b'bolb',b'guls',b' htp',b'htap',b'egmi',b' foe',b'rcip',b'treV',b'sexv',b'gls ',b'cils'):raise ValueError(b[o:o+4])
            return out
        for k in(6,5,7,4):
            try:paints=walk(k);break
            except(ValueError,struct.error) as x:err=x
        else:flags.append(f'paint-table:{err}')
    fs=faces(b,p,buf);blobs=[];a=b.rfind(b'bolb')
    if a>=0:
        o=a+8
        for _ in range(u32(b,a+4)):
            bd=fl(b,o,4);o+=16;text='';size=0
            while cnt:=u32(b,o):
                o+=16;pk=u32(b,o);o+=4
                if pk>>31:size=(pk>>16)&255
                else:size=round(fl(b,o,1)[0],1);o+=4
                o+=4*((pk>>30&1)+(pk>>29&1));face=0
                if pk>>28&1:face=u32(b,o);o+=4
                k=u32(b,o);gl=struct.unpack_from(f'<{cnt}H',b,o+4);o+=4+(k+3&~3);k=u32(b,o);o+=4+(k+3&~3)
                nm=fs[face-1] if 0<face<=len(fs) else None;mp=gmap(nm) if nm else None
                if mp is None:flags.append(f'no-font:{nm}');mp={}
                text+=''.join(mp.get(g,'\ufffd') for g in gl)
            o+=4;blobs.append((text,bd,size))
    objs=[];o=0;m=m0;clip=view;st=[]
    P=lambda i:paints[i-1] if 0<i<=len(paints) else ((0,0,0,0),0)
    def rect(l,t,rr,bb,c,s,rnd):
        q=box(m,l,t,rr,bb)
        if not c[3] or not seen(clip,q):return
        B=(q[0],q[1],q[2]-q[0],q[3]-q[1]);same=next((x for x in objs if x['kind']=='rect' and all(abs(i-j)<=1 for i,j in zip(x['box'],B))),None)
        if same:same['style']+=((c,s),)
        else:objs.append(dict(kind='rect',x=round(B[0],1),y=round(B[1],1),w=round(B[2],1),h=round(B[3],1),box=B,text=None,round=rnd,style=((c,s),)))
    while o<len(ops):
        w=u32(ops,o);op,sz=w>>24,w&0xffffff;q=o+4
        if sz==0xffffff:sz=u32(ops,q);q+=4
        if sz<4:raise ValueError(f'bad op at {o}')
        if op in(30,52):st.append((m,clip))
        elif op==28:
            if st:m,clip=st.pop()
            else:flags.append('unbalanced-restore')
        elif op==35:m=mul(m,1,0,0,1,*fl(ops,q,2))
        elif op==68:v=fl(ops,q,16);m=mul(m,v[0],v[1],v[4],v[5],v[12],v[13])
        elif op in(3,4):
            if u32(ops,q+(16 if op==3 else 48))&15==1:clip=cut(clip,box(m,*fl(ops,q,4)))
        elif op in(21,22):rect(*fl(ops,q+4,4),*P(u32(ops,q)),op==22)
        elif op==40:rect(*fl(ops,q+4,4),P(u32(ops,q))[0],1,False)
        elif op==45:
            t,bd,size=blobs[u32(ops,q+4)-1];x,y=fl(ops,q+8,2);c=P(u32(ops,q))[0];W=bd[2]-bd[0];hh=size or 14
            B=box(m,x,y-hh*.8,x+max(1,W-hh),y+hh*.2)
            if t.strip() and c[3] and seen(clip,B):
                X,Y=m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5];objs.append(dict(kind='text',x=round(X,1),y=round(Y,1),w=W,h=bd[3]-bd[1],text=t,style=(c,size)))
        elif op!=13:flags.append(f'skipped-op:{op}')
        o+=sz
    return objs,flags
