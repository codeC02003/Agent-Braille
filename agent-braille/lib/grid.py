"""Lossless GRID signal: a regular lattice of same-size rects becomes one line of colours plus sparse updates."""
import re
from collections import defaultdict
def even(v,size):
    """sorted coords -> (pitch) if evenly spaced (within 0.6 px), else None"""
    if len(v)<2:return None
    p=(v[-1]-v[0])/(len(v)-1)
    return p if p>=size-.6 and all(abs(v[0]+i*p-a)<=.6 for i,a in enumerate(v)) else None
def uniq(v):
    out=[]
    for a in sorted(v):
        if not out or a-out[-1]>.6:out.append(a)
    return out
def find(objs,col,least=24):
    """-> (grids, other objects). A grid needs >=3 rows and columns and no missing or doubled cells."""
    by=defaultdict(list)
    for o in objs:
        if o['kind']=='rect':by[round(o['w']),round(o['h']),o.get('shape')].append(o)
    G=[];used=set()
    for (w,h,_),l in by.items():
        if len(l)<least:continue
        X,Y=uniq(o['x'] for o in l),uniq(o['y'] for o in l);px,py=even(X,w),even(Y,h)
        if not px or not py or len(X)<3 or len(Y)<3 or len(l)!=len(X)*len(Y):continue
        C={}
        for o in l:C[round((o['y']-Y[0])/py),round((o['x']-X[0])/px)]=col(o)
        if len(C)!=len(l):continue
        G.append(dict(x=X[0],y=Y[0],w=w,h=h,px=px,py=py,cols=len(X),rows=len(Y),cells=C));used|={id(o) for o in l}
    return G,[o for o in objs if id(o) not in used]
def squeeze(s):
    for p in range(1,len(s)//2+1):
        if len(s)%p==0 and s==s[:p]*(len(s)//p):return f'({s[:p]})*{len(s)//p}'
    r=''.join(m[0] if len(m[0])<4 else f'({m[1]})*{len(m[0])}' for m in re.finditer(r'(.)\1*',s));return r
def expand(s):return re.sub(r'\((\w+)\)\*(\d+)',lambda m:m[1]*int(m[2]),s)
A='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
def body(g):
    cs=list(dict.fromkeys(g['cells'].values()))
    if len(cs)>len(A):return ' colours by row: '+' / '.join(' '.join(g['cells'][r,c] for c in range(g['cols'])) for r in range(g['rows']))
    k=dict(zip(cs,A));rows=defaultdict(list)
    for r in range(g['rows']):rows[squeeze(''.join(k[g['cells'][r,c]] for c in range(g['cols'])))].append(r+1)
    def span(v):
        if len(v)>2 and len({b-a for a,b in zip(v,v[1:])})==1:s=v[1]-v[0];return f'{v[0]}-{v[-1]}'+(f' step {s}' if s>1 else '')
        return ','.join(map(str,v))
    return ' '+' '.join(f'{k[c]}={c}' for c in cs)+' | '+' | '.join(f'rows {span(v)}: {p}' for p,v in rows.items())
def head(i,g):return f'GRID #{i} {g["cols"]} columns x {g["rows"]} rows, first cell centre {g["x"]+g["w"]/2:g} {g["y"]+g["h"]/2:g}, step {g["px"]:.4g} {g["py"]:.4g}, cell {g["w"]}x{g["h"]}:'
key=lambda g:(round(g['x']),round(g['y']),g['w'],g['h'],g['cols'],g['rows'])
def diff(i,a,b):
    ch=[p for p in b['cells'] if a['cells'][p]!=b['cells'][p]]
    if not ch:return []
    if len(ch)>24:return [f'GRID #{i} now:'+body(b)]
    return [f'CELL #{i} row {r+1} column {c+1} {b["cells"][r,c]}' for r,c in sorted(ch)]
def parse(lines,state):
    """Reader used only to prove losslessness: signals -> {id:{(r,c):colour}}"""
    for l in lines:
        m=re.match(r'CELL #(\d+) row (\d+) column (\d+) (\S+)',l)
        if m:state[int(m[1])][int(m[2])-1,int(m[3])-1]=m[4];continue
        m=re.match(r'REMOVE #(\d+)$',l)
        if m:state.pop(int(m[1]),None);continue
        m=re.match(r'GRID #(\d+) (?:now|.*?cell \d+x\d+):(.*)',l)
        if not m:continue
        t=m[2]
        if t.startswith(' colours by row: '):state[int(m[1])]={(r,c):v for r,q in enumerate(t[17:].split(' / ')) for c,v in enumerate(q.split())};continue
        leg,*rs=t.split(' | ');k=dict(z.split('=') for z in leg.split());st={}
        for q in rs:
            sp,p=q[5:].split(': ');s=re.match(r'(\d+)-(\d+)(?: step (\d+))?$',sp);R=range(int(s[1]),int(s[2])+1,int(s[3] or 1)) if s else map(int,sp.split(','))
            e=expand(p)
            for r in R:
                for c,ch in enumerate(e):st[r-1,c]=k[ch]
        state[int(m[1])]=st
    return state
