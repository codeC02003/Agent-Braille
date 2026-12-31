"""Names simple drawn figures. Input: subpaths [(points, closed, curved)]. Output: boxes with a shape name; straight axis-aligned strokes become thin boxes."""
import math
NAMES=('circle','oval','ring','triangle','diamond','polygon','cross','plus','line','curve','icon')
SMALL=64 # drawings up to this size whose parts overlap are one icon
def bounds(p):X=[a for a,_ in p];Y=[b for _,b in p];return min(X),min(Y),max(X),max(Y)
def rounded(p):
    """All points on one ellipse that fills the bounding box?"""
    l,t,r,b=bounds(p);a,c=(r-l)/2,(b-t)/2
    if a<2 or c<2:return None
    x,y=(l+r)/2,(t+b)/2
    q=[math.hypot((u-x)/a,(v-y)/c) for u,v in p]
    if min(q)<.9 or max(q)>1.1:return None
    return 'circle' if abs(a-c)<=max(1,.05*a) else 'oval'
def corners(p):
    """Points without repeats and without points in the middle of a straight side."""
    q=[a for i,a in enumerate(p) if i==0 or math.dist(a,p[i-1])>.3]
    if len(q)>1 and math.dist(q[0],q[-1])<=.3:q.pop()
    n=len(q)
    if n<3:return q
    f=lambda a,b,c:abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))>.3*max(1,math.dist(a,c))
    return [b for i,b in enumerate(q) if f(q[i-1],b,q[(i+1)%n])]
def thin(a,b,w):
    """An axis-aligned segment as a thin box, else None."""
    h=max(w,1)/2
    if abs(a[0]-b[0])<=.5:x=(a[0]+b[0])/2;return x-h,min(a[1],b[1]),x+h,max(a[1],b[1])
    if abs(a[1]-b[1])<=.5:y=(a[1]+b[1])/2;return min(a[0],b[0]),y-h,max(a[0],b[0]),y+h
def name(subs,stroke,w):
    """-> [(l,t,r,b,shape or None,outline?)]"""
    subs=[s for s in subs if len(s[0])>1]
    if not subs:return []
    al=[a for s in subs for a in s[0]];out=[]
    if stroke and not any(c for _,_,c in subs):
        seg=[(p[i],p[i+1]) for p,_,_ in subs for i in range(len(p)-1)]+[(p[-1],p[0]) for p,z,_ in subs if z and math.dist(p[-1],p[0])>.3]
        seg=[s for s in seg if math.dist(*s)>.3];T=[thin(a,b,w) for a,b in seg]
        if seg and all(T):
            if len(subs)==1 and len(seg)==4 and len(corners(subs[0][0]))==4:return [(*bounds(al),None,True)]
            return [(*t,None,False) for t in T]
        if len(seg)==2 and len(subs)==2 and crossing(*seg):return [(*bounds(al),'cross',False)]
        if len(seg)==1:return [(*bounds(al),'line',False)]
        for p,z,_ in subs:
            c=corners(p)
            if z or math.dist(p[0],p[-1])<=.3:out.append((*bounds(p),poly(c)or'polygon',False))
            else:out.append((*bounds(p),'line' if len(c)<=2 else 'curve',False))
        return out
    for p,z,c in subs:
        B=bounds(p)
        if c:
            s=rounded(p) if z or not stroke else None
            out.append((*B,('ring' if s=='circle' else s) if stroke and s else s or ('curve' if stroke else 'polygon'),False))
        else:
            q=corners(p)
            if len(q)<3:continue
            s=poly(q);out.append((*B,None if s=='box' else s,False))
    if not stroke and len(out)>1:
        B=bounds(al);big=max(out,key=lambda o:(o[2]-o[0])*(o[3]-o[1]))
        # Later subpaths inside the first are holes: a disc with a round hole is a ring.
        if all(abs(big[i]-B[i])<.5 for i in range(4)):
            s=big[4];return [(*B,'ring' if s=='circle' and any(o is not big and o[4]=='circle' for o in out) else s,False)]
    return out
def poly(q):
    if len(q)==3:return 'triangle'
    if len(q)==4:
        l,t,r,b=bounds(q)
        if min(r-l,b-t)<=max(3,.1*max(r-l,b-t)):return 'box' # a bevelled edge
        if all(min(abs(x-l),abs(x-r))<=.6 and min(abs(y-t),abs(y-b))<=.6 for x,y in q):return 'box'
        if all(min(abs(x-(l+r)/2),abs(y-(t+b)/2))<=.06*max(r-l,b-t) for x,y in q):return 'diamond'
    return 'polygon'
def crossing(s,t):
    """Do two segments cross near both middles?"""
    m=lambda s:((s[0][0]+s[1][0])/2,(s[0][1]+s[1][1])/2)
    return math.dist(m(s),m(t))<=.2*max(math.dist(*s),math.dist(*t)) and .6<math.dist(*s)/math.dist(*t)<1.7
def group(O):
    """Joins overlapping figures of one drawing (same 'run') into one: two lines -> cross or plus, anything else -> icon."""
    R={};rest=[]
    for o in O:(R.setdefault(o['run'],[]) if o.get('run') is not None else rest).append(o)
    drop=set()
    for v in R.values():
        B=lambda o:(o['x'],o['y'],o['x']+o['w'],o['y']+o['h']);sets=[]
        for o in v:
            if max(o['w'],o['h'])>SMALL:continue
            b=B(o);hit=[s for s in sets if b[0]<=s[0][2] and b[2]>=s[0][0] and b[1]<=s[0][3] and b[3]>=s[0][1]];new=[b,[o]]
            for s in hit:new=[(min(new[0][0],s[0][0]),min(new[0][1],s[0][1]),max(new[0][2],s[0][2]),max(new[0][3],s[0][3])),s[1]+new[1]];sets.remove(s)
            sets.append(new)
        for b,g in sets:
            if len(g)<2 or b[2]-b[0]>SMALL or b[3]-b[1]>SMALL:continue
            ln=[o for o in g if o.get('shape')=='line' or min(o['w'],o['h'])<=.3*max(o['w'],o['h'])]
            s='icon';mid=[(o['x']+o['w']/2,o['y']+o['h']/2) for o in g]
            if all(o.get('shape') is None for o in g) and not(len(g)==2 and math.dist(*mid)<=.2*max(b[2]-b[0],b[3]-b[1])):continue # edges and corners of a box, not a figure
            if len(g)==2 and len(ln)==2:s='cross' if all(o.get('shape')=='line' for o in g) else 'plus' if (g[0]['w']>g[0]['h'])!=(g[1]['w']>g[1]['h']) else 'icon'
            k=g[0];k.update(x=round(b[0],1),y=round(b[1],1),w=round(b[2]-b[0],1),h=round(b[3]-b[1],1),box=(b[0],b[1],b[2]-b[0],b[3]-b[1]),shape=s);drop|={id(o) for o in g[1:]}
    return [o for o in O if id(o) not in drop]
