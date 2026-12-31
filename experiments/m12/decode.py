"""Sandbox-safe decoder: Skia pictures taken from Chrome's trace -> objects. No DOM, AX tree or pixels.
Differs from m1/decode.py: fonts are looked up by name on this Mac, plus transforms, clips and fractional font sizes.
M12 adds gradients, repeated background tiles, paths, ovals, point lines and path clips."""
import struct,glob,re,math
import shapes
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
def stops(b,o,nm,sz):
    """One serialised gradient -> dict, or None. Colours are averaged with alpha taken into account."""
    end=o+sz;fg,n=u32(b,o),u32(b,o+4);o+=8
    if not 2<=n<=256 or fg>>30&1:return None
    C=[fl(b,o+16*i,4) for i in range(n)];o+=16*n
    if fg>>29&1:o+=4+(u32(b,o)+3&~3)
    if fg>>31:
        if u32(b,o)!=n:return None
        S=list(fl(b,o+4,n));o+=4+4*n
    else:S=[i/(n-1) for i in range(n)]
    if nm=='SkLinearGradient' and end-o<16:return None
    return dict(kind=nm,C=C,S=S,repeat=fg>>8&15==1,pts=fl(b,o,4) if nm=='SkLinearGradient' else None)
def mean(C,S):
    """Average colour of a piece of a gradient."""
    T=max(1e-9,S[-1]-S[0]);w=[0]*len(C)
    for i in range(len(C)-1):d=(S[i+1]-S[i])/T if S[-1]>S[0] else 1/(len(C)-1);w[i]+=d/2;w[i+1]+=d/2
    a=sum(q*c[3] for q,c in zip(w,C))
    if a<=.004:return (0,0,0,0)
    return tuple(round(max(0,min(1,sum(q*c[k]*c[3] for q,c in zip(w,C))/a))*255) for k in range(3))+(max(1,round(min(1,a)*255)),)
def shader(b,o,i,sz,names):
    """-> dict(kind,mat,...) for gradients and repeated tiles, None for anything else."""
    nm=names[i-1] if 0<i<=len(names) else ''
    if nm=='SkLocalMatrixShader':
        v=fl(b,o,9);j=u32(b,o+36);s=shader(b,o+44,j,u32(b,o+40),names) if j else None
        if s:a=s['mat'];s['mat']=mul((v[0],v[3],v[1],v[4],v[2],v[5]),*a)
        return s
    s=None
    if nm.endswith('Gradient'):s=stops(b,o,nm,sz)
    elif nm=='SkPictureShader':
        j=b.find(b'skiapict',o,o+sz)
        if j>=0:s=dict(kind=nm,pic=b[j:o+sz],tile=fl(b,o+8,4),names=names)
    if s:s['mat']=(1,0,0,1,0,0)
    return s
def split(g,l,t,r,bb):
    """A gradient over a box -> [(box, colour)]. It is cut where the colour jumps, so stripes and thin lines come out as boxes."""
    C,S=g['C'],g['S'];all_=[((l,t,r,bb),mean(C,S))]
    if g['kind']!='SkLinearGradient':return all_
    m=g['mat'];x0,y0,x1,y1=g['pts'];p=(m[0]*x0+m[2]*y0+m[4],m[1]*x0+m[3]*y0+m[5]);q=(m[0]*x1+m[2]*y1+m[4],m[1]*x1+m[3]*y1+m[5]);dx,dy=q[0]-p[0],q[1]-p[1]
    if min(abs(dx),abs(dy))>.01*max(abs(dx),abs(dy),1e-6):return all_
    ax=0 if abs(dx)>abs(dy) else 1;D=(dx,dy)[ax];z=p[ax];lo,hi=((l,r),(t,bb))[ax]
    if abs(D)<.01:return all_
    runs=[[0]]
    for i in range(1,len(C)):
        if (S[i]-S[i-1])*abs(D)<=.6 and max(abs(a-c) for a,c in zip(C[i],C[i-1]))>.02:runs.append([i])
        else:runs[-1].append(i)
    if len(runs)<2:return all_
    out=[];per=abs(D) if g['repeat'] else 0;ks=range(0,1)
    if per:
        if (hi-lo)/per>200 or per<6:return all_
        a,c=sorted(((lo-z)/D,(hi-z)/D));ks=range(math.floor(a),math.ceil(c)+1)
    for k in ks:
        for j,R in enumerate(runs):
            a,c=S[R[0]]+k,S[R[-1]]+k
            if not per:
                if j==0:a=-1e6
                if j==len(runs)-1:c=1e6
            u,v=sorted((z+a*D,z+c*D));u,v=max(u,lo),min(v,hi)
            col=mean([C[i] for i in R],[S[i] for i in R]) if len(R)>1 else mean([C[R[0]]]*2,[0,1])
            if v-u>.4 and col[3]:out.append((((u,t,v,bb) if ax==0 else (l,u,r,v)),col))
    return out
def tiles(g,l,t,r,b):
    """A repeated tile over a box -> [(box, colour, outline?, shape)]. A line that crosses its whole tile becomes one long line."""
    if 'objs' not in g:
        T=g['tile'];g['objs']=[o for o in decode(g['pic'],view=T,names=g['names'])[0] if o['kind']=='rect']
    T=g['tile'];m=g['mat'];W,H=(T[2]-T[0])*m[0],(T[3]-T[1])*m[3];out=[]
    if W<=0 or H<=0 or abs(m[1])+abs(m[2])>1e-6:return []
    for o in g['objs']:
        x,y,w,h=o['box'];x,y=max(x,T[0]),max(y,T[1]);w,h=min(o['box'][0]+w,T[2])-x,min(o['box'][1]+h,T[3])-y
        c,s=o['style'][-1];X,Y,w,h=m[0]*x+m[4],m[3]*y+m[5],w*m[0],h*m[3];fx,fy=w>=W-.6,h>=H-.6
        if (not fx and W<6) or (not fy and H<6):fx=fy=True # a fine texture, not separate things
        I=[None] if fx else range(math.floor((l-X-w)/W)+1,math.ceil((r-X)/W));J=[None] if fy else range(math.floor((t-Y-h)/H)+1,math.ceil((b-Y)/H))
        if len(I)*len(J)>1500:I=J=[None]
        for i in I:
            for j in J:
                a,d=(l,r) if i is None else (max(l,X+i*W),min(r,X+i*W+w));e,f=(t,b) if j is None else (max(t,Y+j*H),min(b,Y+j*H+h))
                if d-a>.4 and f-e>.4:out.append(((a,e,d,f),c,s,o.get('shape')))
    return out
def figures(b,a):
    """The path table -> list of [(points, closed, curved)]."""
    o=a+12;out=[]
    for _ in range(u32(b,a+8)):
        if u32(b,o)>>28==1: # a rounded box: rectangle, eight radii, start corner
            l,t,r,d,*R=fl(b,o+4,12);o+=56;x,y=(l+r)/2,(t+d)/2
            if min(R)>=.48*max(r-l,d-t):out.append([([(x+(r-l)/2*math.cos(i*math.pi/8),y+(d-t)/2*math.sin(i*math.pi/8)) for i in range(16)],True,True)])
            else:out.append([([(l,t),(r,t),(r,d),(l,d)],True,False)])
            continue
        n,k,v=u32(b,o+4),u32(b,o+8),u32(b,o+12);o+=16;p=list(zip(*[iter(fl(b,o,2*n))]*2)) if n else [];o+=8*n;w=fl(b,o,k);o+=4*k;V=b[o:o+v];o+=v+3&~3;S=[];i=kk=0
        for q in V:
            if q==0:S.append([[p[i]],False,False]);i+=1;continue
            if q==5:
                if S:S[-1][1]=True
                continue
            if not S or q>5:raise ValueError('path')
            s=S[-1];z=s[0][-1];c=p[i:i+(1,1,2,2,3)[q]];i+=len(c)
            if q>1:
                s[2]=True
                for u in(.25,.5,.75):
                    e=1-u
                    if q==4:s[0].append(tuple(e**3*z[d]+3*e*e*u*c[0][d]+3*e*u*u*c[1][d]+u**3*c[2][d] for d in(0,1)))
                    else:g=w[kk] if q==3 else 1;f=e*e+2*e*u*g+u*u;s[0].append(tuple((e*e*z[d]+2*e*u*g*c[0][d]+u*u*c[1][d])/f for d in(0,1)))
                if q==3:kk+=1
            s[0].append(c[-1])
        out.append([tuple(s) for s in S])
    return out
def decode(b,m0=(1,0,0,1,0,0),view=(0,0,1000,700),names=None):
    r=b.find(b'daer');n=u32(b,r+4);r+=4*(names is not None and u32(b,r+8)==n);ops=b[r+8:r+8+n];p=r+8+n;buf=max(p,b.find(b'yara',p));flags=[];paints=[];past=buf;a=b.find(b' tnp',buf)
    if names is None:
        names=[];o=b.find(b'tcaf',p,buf)
        if o>=0:
            k=u32(b,o+8);o+=12
            for _ in range(k):names.append(b[o+1:o+1+b[o]].decode('latin1'));o+=1+b[o]
    if a>=0:
        def walk(k):
            o=a+8;out=[]
            for _ in range(u32(b,a+4)):
                v=fl(b,o+8,4);wd=fl(b,o,1)[0];pk=u32(b,o+24);o+=28;fx=False;sh=None
                if pk>>24&2: # effects follow as k optional (factory,size,bytes) records
                    fx=True
                    for _ in range(k):
                        i=u32(b,o);o+=4
                        if i:
                            if i<=len(names) and re.search('Shader$|Gradient$',names[i-1]) and not sh:sh=(o+4,i,u32(b,o))
                            o+=4+(u32(b,o)+3&~3)
                c=[round(max(0,min(1,z))*255) for z in v]
                if c[:2]==[255,255] and c[2] in(253,254):c[2]=255 # our own refresh nudge
                out.append((tuple(c),(pk>>20)&3,wd,sh))
            if b[o:o+4] not in(b'bolb',b'guls',b' htp',b'htap',b'egmi',b' foe',b'rcip',b'treV',b'sexv',b'gls ',b'cils'):raise ValueError(b[o:o+4])
            return out,o
        for k in(6,5,7,4):
            try:paints,past=walk(k);break
            except(ValueError,struct.error) as x:err=x
        else:flags.append(f'paint-table:{err}')
    G=[]
    for c,s,w,sh in paints:
        g=None
        if sh:
            try:g=shader(b,*sh,names)
            except(ValueError,struct.error,IndexError):flags.append('shader')
            if g and 'C' in g:c=mean(g['C'],g['S'])
        G.append((c,s,w,g))
    paints=G;F=[];a=b.find(b' htp',past)
    if a>=0:
        try:F=figures(b,a)
        except(ValueError,struct.error,IndexError):flags.append('path-table')
    fs=faces(b,p,buf);blobs=[];a=b.rfind(b'bolb')
    if a>=past:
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
    objs=[];o=0;m=m0;clip=view;st=[];cs=None;run=0
    P=lambda i:paints[i-1] if 0<i<=len(paints) else ((0,0,0,0),0,0,None)
    def rect(l,t,rr,bb,c,s,rnd,w=0,g=None,shape=None,part=None):
        q=box(m,l,t,rr,bb)
        if not seen(clip,q):return
        if g and s!=1:
            if g['kind']=='SkPictureShader':
                try:v=tiles(g,l,t,rr,bb)
                except(ValueError,struct.error,IndexError):flags.append('tile');v=[]
                for z,k,y,n in v:rect(*z,k,y,False,shape=n)
                return
            v=split(g,l,t,rr,bb)
            if len(v)>1 or (v and v[0][0]!=(l,t,rr,bb)):
                for z,k in v:rect(*z,k,s,False)
                return
        if not c[3]:return
        if cs and s!=1 and shape is None and min(cs[2]-cs[0],cs[3]-cs[1])>4 and q[0]<=cs[0]+1 and q[1]<=cs[1]+1 and q[2]>=cs[2]-1 and q[3]>=cs[3]-1:q=cs[:4];shape=cs[4] # a fill cut to a figure
        B=(q[0],q[1],q[2]-q[0],q[3]-q[1]);same=next((x for x in objs if x['kind']=='rect' and all(abs(i-j)<=1 for i,j in zip(x['box'],B))),None)
        if same:same['style']+=((c,s),);same['shape']=same.get('shape') or shape
        else:objs.append(dict(kind='rect',x=round(B[0],1),y=round(B[1],1),w=round(B[2],1),h=round(B[3],1),box=B,text=None,round=rnd,style=((c,s),),shape=shape,run=part))
    def draw(subs,pt):
        c,s,w,_=P(pt);k=math.sqrt(abs(m[0]*m[3]-m[1]*m[2])) or 1;S=[([(m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5]) for x,y in p],z,v) for p,z,v in subs]
        for l,t,r,b_,n,line in shapes.name(S,s==1,w*k):
            if not c[3] or not seen(clip,(l,t,r,b_)):continue
            if n is None:l,t,r,b_=cut(clip,(l,t,r,b_)) # lines end where their drawing is cut off
            objs.append(dict(kind='rect',x=round(l,1),y=round(t,1),w=round(r-l,1),h=round(b_-t,1),box=(l,t,r-l,b_-t),text=None,round=False,style=((c,1 if line else 0),),shape=n,run=run))
    while o<len(ops):
        w=u32(ops,o);op,sz=w>>24,w&0xffffff;q=o+4
        if sz==0xffffff:sz=u32(ops,q);q+=4
        if sz<4:raise ValueError(f'bad op at {o}')
        if op in(30,52):st.append((m,clip,cs))
        elif op==28:
            if st:m,clip,cs=st.pop()
            else:flags.append('unbalanced-restore')
        elif op==35:m=mul(m,1,0,0,1,*fl(ops,q,2))
        elif op==68:v=fl(ops,q,16);m=mul(m,v[0],v[1],v[4],v[5],v[12],v[13])
        elif op in(3,4):
            if u32(ops,q+(16 if op==3 else 48))&15==1:clip=cut(clip,box(m,*fl(ops,q,4)))
        elif op==1:
            f=F[u32(ops,q)-1] if 0<u32(ops,q)<=len(F) else None
            if f and u32(ops,q+4)&15==1:
                n=shapes.name([([(m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5]) for x,y in p],True,v) for p,_,v in f],False,0)
                if n:B=shapes.bounds([(a,c) for z in n for a,c in((z[0],z[1]),(z[2],z[3]))]);clip=cut(clip,B);cs=(*B,n[0][4]) if len(n)==1 and n[0][4] in('circle','oval','ring','triangle','diamond') else None
        elif op in(21,22):
            c,s,w,g=P(u32(ops,q));l,t,rr,bb=fl(ops,q+4,4);n=None;run+=1
            if op==22 and min(rr-l,bb-t)>=6 and min(fl(ops,q+20,8))>=.48*max(rr-l,bb-t):n='ring' if s==1 else 'circle'
            rect(l,t,rr,bb,c,s,op==22,w,g,n)
        elif op==40:
            l,t,rr,bb=fl(ops,q+4,4);run+=1;rect(l,t,rr,bb,P(u32(ops,q))[0],1,False,shape='ring' if min(rr-l,bb-t)>=6 and min(fl(ops,q+20,8))>=.48*max(rr-l,bb-t) else None)
        elif op==12:
            l,t,rr,bb=fl(ops,q+4,4);A=[(l+(rr-l)*(1+math.cos(i*math.pi/8))/2,t+(bb-t)*(1+math.sin(i*math.pi/8))/2) for i in range(16)];draw([(A,True,True)],u32(ops,q))
        elif op==14:
            i=u32(ops,q+4)
            if 0<i<=len(F):draw(F[i-1],u32(ops,q))
        elif op==16:
            k=u32(ops,q+8);v=list(zip(*[iter(fl(ops,q+12,2*k))]*2))
            if u32(ops,q+4)==1:draw([([v[i],v[i+1]],False,False) for i in range(0,k-1,2)],u32(ops,q))
        elif op==45:
            t,bd,size=blobs[u32(ops,q+4)-1];x,y=fl(ops,q+8,2);run+=1;c=P(u32(ops,q))[0];W=bd[2]-bd[0];hh=size or 14
            B=box(m,x,y-hh*.8,x+max(1,W-hh),y+hh*.2)
            if t.strip() and c[3] and seen(clip,B):
                X,Y=m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5];objs.append(dict(kind='text',x=round(X,1),y=round(Y,1),w=W,h=bd[3]-bd[1],text=t,style=(c,size)))
        elif op!=13:flags.append(f'skipped-op:{op}')
        o+=sz
    return shapes.group(objs),flags
