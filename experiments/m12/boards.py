"""Implicit grids: lines that cross at regular steps form a board, even when the cells themselves are not drawn."""
import re
from collections import defaultdict
near=lambda a,b,t:abs(a-b)<=t
def lines(O):
    """Thin boxes -> joined vertical and horizontal lines [pos, start, end, members]."""
    V=[];H=[]
    for o in O:
        if o['kind']!='rect' or o.get('shape') not in(None,'line') or all(s==1 for _,s in o['style']):continue
        a,b=o['w'],o['h']
        if a<=10 and b>=max(12,3*a):V.append([o['x']+a/2,o['y'],o['y']+b,[o]])
        elif b<=10 and a>=max(12,3*b):H.append([o['y']+b/2,o['x'],o['x']+a,[o]])
    def join(L):
        out=[]
        for l in sorted(L,key=lambda l:(round(l[0]/2),l[1])):
            m=next((k for k in reversed(out[-80:]) if near(k[0],l[0],4) and l[1]<=k[2]+4),None)
            if m:m[2]=max(m[2],l[2]);m[1]=min(m[1],l[1]);m[3]+=l[3]
            else:out.append(l)
        return [l for l in out if l[2]-l[1]>=40]
    return join(V),join(H)
def classes(L):
    C=[]
    for l in L:
        c=next((c for c in C if near(c[0][1],l[1],8) and near(c[0][2],l[2],8)),None)
        if c:c.append(l)
        else:C.append([l])
    return [sorted(c,key=lambda l:l[0]) for c in C if len(c)>1]
def bands(L,a,b):
    """Line positions plus the open ends of the crossing lines -> cell edges, or None if the steps are irregular."""
    P=[l[0] for l in L];g=[q-p for p,q in zip(P,P[1:])];s=sorted(g)[len(g)//2]
    if P[0]-a>.5*s:P.insert(0,P[0]-s if near(P[0]-s,a,.35*s) else a)
    if b-P[-1]>.5*s:P.append(P[-1]+s if near(P[-1]+s,b,.35*s) else b)
    g=[q-p for p,q in zip(P,P[1:])]
    return P if len(g)>1 and min(g)>=12 and max(g)<=1.35*min(g) and len(g)<=64 else None
def content(O,X,Y):
    """What each cell holds: text first, then a drawn figure, then a coloured fill."""
    T=defaultdict(list);S={};F={}
    # A nearly opaque area drawn later hides what is under it, such as the page behind a dialog.
    cover=[(n,o) for n,o in enumerate(O) if o['kind']=='rect' and o['w']*o['h']>=(X[-1]-X[0])*(Y[-1]-Y[0])/2 and not o.get('shape') and any(s!=1 and k[3]>=225 for k,s in o['style'])]
    for n,o in enumerate(O):
        if o['kind']=='text':
            if not o['text'].strip():continue
            z=o['style'][1] or 14;x=o['x']+max(4,o['w']-(z if o['h']!=14 else 0))/2;y=o['y']-.35*z
        else:x,y=o['x']+o['w']/2,o['y']+o['h']/2
        c=next((i for i in range(len(X)-1) if X[i]<=x<X[i+1]),None);r=next((i for i in range(len(Y)-1) if Y[i]<=y<Y[i+1]),None)
        if c is None or r is None or any(m>n and k['x']-1<=x<=k['x']+k['w']+1 and k['y']-1<=y<=k['y']+k['h']+1 for m,k in cover):continue
        if o['kind']=='text' and any(abs(x-z)<=3 and o['text'].strip()==t for z,t in T[r,c]):continue # a shadow of the same text
        if o['kind']=='text':T[r,c].append((x,re.sub(r'\s+',' ',o['text']).strip()));continue
        w,h=X[c+1]-X[c],Y[r+1]-Y[r]
        if o['w']>w+4 or o['h']>h+4 or max(o['w']/w,o['h']/h)<(.15 if o.get('shape') else .25):continue
        k,s=o['style'][-1]
        if o.get('shape'):S[r,c]=o['shape']+' %02x%02x%02x'%k[:3]
        elif s!=1 and k[3]>=40 and min(o['w'],o['h'])>4:F[r,c]='%02x%02x%02x'%k[:3]
    return {**F,**S,**{k:'"'+' '.join(t for _,t in sorted(v)).replace('"',"'")[:24]+'"' for k,v in T.items()}},max([len(v) for v in T.values()],default=0),len(T)
def find(O,known=(),grids=()):
    """-> (boards, ids of the line objects used). A board needs at least 2x2 cells; page layouts full of text are not boards."""
    V,H=lines(O);A=[]
    for v in classes(V):
        for h in classes(H):
            x0,x1,y0,y1=h[0][1],h[0][2],v[0][1],v[0][2]
            if v[0][0]<x0-8 or v[-1][0]>x1+8 or h[0][0]<y0-8 or h[-1][0]>y1+8:continue
            X,Y=bands(v,x0,x1),bands(h,y0,y1)
            if X and Y:A.append(((len(X)-1)*(len(Y)-1),X,Y,v+h))
    out=[];used=set()
    for n,X,Y,L in sorted(A,key=lambda a:-a[0]):
        m={id(o) for l in L for o in l[3]}
        if m&used:continue
        # Cells that are already told as a coloured grid are not told twice; only the lines go.
        if any(k['cols']==len(X)-1 and k['rows']==len(Y)-1 and near(k['x']+k['w']/2,mids(X)[0],3) and near(k['y']+k['h']/2,mids(Y)[0],3) for k in grids):used|=m;continue
        C,most,texts=content([o for o in O if id(o) not in m],X,Y);g=dict(X=X,Y=Y,cells=C)
        if not any(same(g,k) for k in known) and (most>3 or texts>.7*n):continue
        used|=m;out.append(g)
    return out,used
size=lambda P:(P[-1]-P[0])/(len(P)-1)
def same(a,b):return len(a['X'])==len(b['X']) and len(a['Y'])==len(b['Y']) and near(size(a['X']),size(b['X']),1.5) and near(size(a['Y']),size(b['Y']),1.5)
def mids(P):return [round((a+b)/2) for a,b in zip(P,P[1:])]
def axis(P):
    m=mids(P)
    if len(m)<=12:return ' '.join(map(str,m))
    return f'{m[0]} to {m[-1]} step {(m[-1]-m[0])/(len(m)-1):.4g}'
MOST=24 # filled cells named in one message
def full(i,g):
    v=sorted(g['cells'].items());c=', '.join(f'r{r+1}c{k+1} {v}' for (r,k),v in v[:MOST])+(f' and {len(v)-MOST} more' if len(v)>MOST else '')
    return f'board {i}: {len(g["X"])-1} columns x {len(g["Y"])-1} rows, cell centres x {axis(g["X"])}, y {axis(g["Y"])}; '+(f'filled: {c}' if c else 'all empty')
def place(g):return mids(g['X']),mids(g['Y'])
class Boards:
    def __init__(s):s.now={}
    def update(s,O,new,grids=()):
        """-> (objects without board lines, messages)"""
        G,used=find(O,list(s.now.values()),grids);L=[];left=dict(s.now);now={}
        for g in G:
            i=min((k for k,o in left.items() if same(o,g)),key=lambda k:abs(left[k]['X'][0]-g['X'][0])+abs(left[k]['Y'][0]-g['Y'][0]),default=None)
            if i is None:i=new();L.append(full(i,g))
            else:
                o=left.pop(i);d=sorted(k for k in {*o['cells'],*g['cells']} if o['cells'].get(k)!=g['cells'].get(k))
                if place(o)!=place(g) or len(d)>MOST:L.append(full(i,g))
                elif d:L.append(f'board {i} '+', '.join(f'r{r+1}c{c+1} {g["cells"].get((r,c),"empty")}' for r,c in d))
                else:g=o
            now[i]=g
        s.now=now
        return [o for o in O if id(o) not in used],[f'gone board {i}' for i in left]+L
