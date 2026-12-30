"""Persistent identity + signal encoder. Weights/threshold from the planner (ChatGPT)."""
import math
from difflib import SequenceMatcher
W=dict(text=.4,prox=.3,geom=.2,style=.1); MIN=.70; SCALE=300
def hungarian(c):
    """min-cost assignment, square matrix; returns column for each row"""
    n=len(c);u=[0]*(n+1);v=[0]*(n+1);p=[0]*(n+1);way=[0]*(n+1)
    for i in range(1,n+1):
        p[0]=i;j0=0;mv=[math.inf]*(n+1);used=[False]*(n+1)
        while True:
            used[j0]=True;i0=p[j0];d=math.inf;j1=0
            for j in range(1,n+1):
                if not used[j]:
                    cur=c[i0-1][j-1]-u[i0]-v[j]
                    if cur<mv[j]: mv[j]=cur;way[j]=j0
                    if mv[j]<d: d=mv[j];j1=j
            for j in range(n+1):
                if used[j]: u[p[j]]+=d;v[j]-=d
                else: mv[j]-=d
            j0=j1
            if not p[j0]: break
        while j0: p[j0]=p[way[j0]];j0=way[j0]
    r=[0]*n
    for j in range(1,n+1): r[p[j]-1]=j-1
    return r
def col(o): return '#%02x%02x%02x'%o['style'][0][0][:3]
def sim(a,b):
    if a['kind']!=b['kind']: return 0
    d=math.hypot(a['x']-b['x'],a['y']-b['y'])
    s=dict(prox=max(0,1-d/SCALE),style=float(a['style']==b['style']),
           geom=min(a['w'],b['w'])/max(a['w'],b['w'],1e-6)*min(a['h'],b['h'])/max(a['h'],b['h'],1e-6))
    if a['text'] is not None: s['text']=SequenceMatcher(None,a['text'],b['text']).ratio()
    v=sum(W[k]*x for k,x in s.items())/sum(W[k] for k in s)
    # planner's rule alone rejects a full text change in place (max 0.6), so allow it explicitly
    if a['text'] is not None and d<=2 and s['style']==1: v=max(v,MIN)
    return v
class Tracker:
    def __init__(s,rich=False): s.live={};s.n=0;s.rich=rich
    def update(s,objs):
        ids=list(s.live);n=max(len(ids),len(objs));out=[]
        S=[[sim(s.live[ids[i]],objs[j]) if i<len(ids) and j<len(objs) else 0 for j in range(n)] for i in range(n)]
        S=[[x if x>=MIN else 0 for x in r] for r in S]
        m=hungarian([[1-x for x in r] for r in S]) if n else []
        new={};hit=set();unsure=set()
        pr=[(i,m[i]) for i in range(len(ids)) if S[i][m[i]]]
        for a,(i,j) in enumerate(pr):
            for k,l in pr[a+1:]:
                if S[i][l] and S[k][j] and S[i][l]+S[k][j]>=S[i][j]+S[k][l]-.02: unsure|={i,k}
        for i,k in enumerate(ids):
            j=m[i]
            if S[i][j]:
                a,b=s.live[k],objs[j];hit.add(j);new[k]=b
                dx,dy=b['x']-a['x'],b['y']-a['y']
                if abs(dx)+abs(dy)>.5: out.append(f'MOVE #{k} {dx:+g} {dy:+g}'+(' UNCERTAIN' if i in unsure else ''))
                if a['text']!=b['text']: out.append(f'TEXT #{k} "{b["text"]}"')
                if s.rich and a['kind']=='rect' and col(a)!=col(b): out.append(f'COLOR #{k} {col(b)}')
            else: out.append(f'REMOVE #{k}')
        for j,b in enumerate(objs):
            if j not in hit:
                s.n+=1;new[s.n]=b
                out.append(f'CREATE #{s.n} '+(f'TEXT "{b["text"]}" {b["x"]:g} {b["y"]:g}' if b['kind']=='text' else f'RECT {b["x"]:g} {b["y"]:g} {b["w"]:g} {b["h"]:g}'+(' '+col(b) if s.rich else '')))
        s.live=new;return out
