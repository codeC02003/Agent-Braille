"""stdin JSON {layers,canvas,goal|look|audit} -> stdout {signals,...}. M10: per-layer cache fed by paint events, optional attention. M12: shapes and boards."""
import sys,json,re,pathlib;H=pathlib.Path(__file__).parent;sys.path.insert(0,str(H));sys.path.insert(1,str(H.parent/'m1'))
from decode import decode
import track,grid,attend,boards,shapes
from collections import defaultdict,Counter
class Tracker(track.Tracker):
    def update(s,objs):
        key=lambda o:(o['kind'],round(o['x']),round(o['y']),round(o['w']),round(o['h']),o['text'],o.get('shape'));at=defaultdict(list)
        for j,o in enumerate(objs):at[key(o)].append(j)
        pin={}
        for k,o in s.live.items():
            l=at.get(key(o))
            if l:j=l.pop(0);pin[k]=objs[j];objs[j]=None
        s.live={k:o for k,o in s.live.items() if k not in pin};rest=[o for o in objs if o];un=set()
        if not s.live or not rest or max(len(s.live),len(rest))>250:
            s.live={}
            for o in rest:s.n+=1;s.live[s.n]=o
        else:un={int(m[1]) for l in super().update(rest) if (m:=re.match(r'MOVE #(\d+).*UNCERTAIN',l))}
        s.live.update(pin);s.live=dict(sorted(s.live.items()));return un
T=Tracker(rich=True);BD=boards.Boards()
def fresh_id():T.n+=1;return T.n
def conv(cs):
    out={};n=0
    for c in cs:
        v=c['c'];col=(0,0,0,255)
        if v[0]=='#':col=tuple(int(v[i:i+2],16) for i in(1,3,5))+(255,)
        elif v.startswith('rgba'):z=v[5:-1].split(',');col=tuple(int(q) for q in z[:3])+(round(float(z[3])*255),)
        if not col[3]:continue
        if 't' in c:out['t',c['x'],c['y'],c['t']]=dict(kind='text',x=c['x'],y=c['y'],w=c['w'],h=c['h'],text=c['t'],style=(col,14));continue
        if 'p' in c:
            n+=1
            for l,t,r,b,s,line in shapes.name([(q[0],q[1],q[2]) for q in c['p']],c['s']==1,c['lw']):
                out['p',n,l,t,r,b]=dict(kind='rect',x=round(l,1),y=round(t,1),w=round(r-l,1),h=round(b-t,1),box=(l,t,r-l,b-t),text=None,round=False,style=((col,1 if line else 0),),shape=s,run=0)
            continue
        b=(c['x'],c['y'],c['w'],c['h']);k=tuple(round(z) for z in b)
        if k in out:out[k]['style']+=((col,c['s']),)
        else:out[k]=dict(kind='rect',x=b[0],y=b[1],w=b[2],h=b[3],box=b,text=None,round=False,style=((col,c['s']),))
    return shapes.group(list(out.values()))
edge=lambda o,r:(r['x']-o['x'],r['y']-o['y'],o['x']+o['w']-r['x']-r['w'],o['y']+o['h']-r['y']-r['h'])
RING=((0,95,204,255),(16,16,16,255)) # Chrome's default focus ring colours
def tidy(O):
    """Drop drop-shadows, fold outlines into their box, attach lines to text; returns objects and the focused box."""
    out=[];focus=None
    for i,o in enumerate(O):
        if o['kind']=='rect':
            line=all(s==1 for _,s in o['style'])
            if not line and any(p['kind']=='rect' and abs(p['w']-o['w'])<=1 and abs(p['h']-o['h'])<=1 and .9<abs(p['x']-o['x'])+abs(p['y']-o['y'])<=14 for p in O[i+1:i+3]):continue # shadow
            if line:
                r=next((r for r in reversed(out) if r['kind']=='rect' and all(-1.5<=z<=6 for z in edge(o,r)) and max(edge(o,r))<=6),None)
                if r:
                    ring=max(edge(o,r))>=1.2 or any(c in RING for c,_ in o['style'])
                    if ring:focus=r
                    else:r['style']+=o['style']
                    continue
                if any(c in RING for c,_ in o['style']):continue
            elif any(c==RING[0] and s==1 for c,s in o['style']):
                focus=o;o['style']=tuple(z for z in o['style'] if not(z[1]==1 and (z[0]==RING[0] or z[0]==(255,255,255,255)))) or o['style']
            if o['h']<=3 and o['w']>=4:
                t=next((t for t in O if t['kind']=='text' and abs(o['x']-t['x'])<=3 and o['w']<=t['w']+4 and -.35*(t['style'][1] or 14)<=t['y']-(o['y']+o['h']/2)<=.55*(t['style'][1] or 14)),None)
                if t:t['mark']='struck' if t['y']-(o['y']+o['h']/2)>.12*(t['style'][1] or 14) else 'underlined';continue
        out.append(o)
    return out,focus
def hx(c):h='%02x%02x%02x'%c[:3];return h[::2] if h[0]==h[1] and h[2]==h[3] and h[4]==h[5] else h
def snap(o):
    """Exactly what the agent is told about one object."""
    X,Y=round(o['x']),round(o['y'])
    if o['kind']=='text':return dict(k='t',x=X,y=Y,t=re.sub(r'\s+',' ',o['text']).strip(),c=hx(o['style'][0]),m=o.get('mark') or 'plain')
    fill=[c for c,s in o['style'] if s!=1];line=[c for c,s in o['style'] if s==1]
    return dict(k='b',x=X,y=Y,w=round(o['x']+o['w'])-X,h=round(o['y']+o['h'])-Y,c=hx(fill[-1]) if fill else '-',b=hx(line[-1]) if line else '-',s=o.get('shape') or '')
def ids(v):
    v=sorted(v);out=[];i=0
    while i<len(v):
        j=i
        while j+1<len(v) and v[j+1]==v[j]+1:j+=1
        out.append(f'{v[i]}-{v[j]}' if j>i+1 else ','.join(map(str,v[i:j+1])));i=j+1
    return ','.join(out)
q=lambda t:'"'+t.replace('"','”')+'"'
def say(old,new,un):
    L=[];gone=[i for i in old if i not in new]
    if gone:L.append('gone '+ids(gone))
    mv=defaultdict(list)
    for i,b in new.items():
        a=old.get(i)
        if not a:continue
        if b['k']=='b' and (a['w'],a['h'])!=(b['w'],b['h']):L.append(f'{i} box {b["x"]},{b["y"]} {b["w"]}x{b["h"]}')
        elif (a['x'],a['y'])!=(b['x'],b['y']):mv[b['x']-a['x'],b['y']-a['y']].append(i)
    for (dx,dy),v in mv.items():L.append(f'move {ids(v)} {dx:+d},{dy:+d}'+(' uncertain' if set(v)&un else ''))
    fresh={i:b for i,b in new.items() if i not in old};boxes={i:b for i,b in fresh.items() if b['k']=='b'};inside=defaultdict(list);home={}
    for i,b in new.items():
        if b['k']!='t':continue
        c=[(z['w']*z['h'],j) for j,z in new.items() if z['k']=='b' and z['x']-1<=b['x']<=z['x']+z['w'] and z['y']<=b['y']-4<=z['y']+z['h']]
        if c:j=min(c)[1];inside[j].append(i)
    for j,v in inside.items(): # one text alone in a control-sized box: say it with the box
        if len(v)==1 and v[0] in fresh and j in boxes and boxes[j]['h']<=64:home[v[0]]=j
    text={j:i for i,j in home.items()}
    for i,b in fresh.items():
        if i in home:continue
        if b['k']=='b':
            s=f'+{i} box {b["x"]},{b["y"]} {b["w"]}x{b["h"]} {b["c"]}'+(' '+b['s'] if b['s'] else '')+(f' border {b["b"]}' if b['b']!='-' and b['b']!=b['c'] and b['c']=='-' else '')
            if i in text:k=text[i];s+=f' {q(new[k]["t"])}'+(f'={k}' if k!=i+1 else '')+(f' {new[k]["m"]}' if new[k]['m']!='plain' else '')
        else:s=f'+{i} {q(b["t"])} {b["x"]},{b["y"]}'+(f' {b["m"]}' if b['m']!='plain' else '')
        L.append(s)
    st=defaultdict(list)
    for i,b in new.items():
        a=old.get(i)
        if not a:continue
        if b['k']=='t' and a['t']!=b['t']:L.append(f'{i}={q(b["t"])}')
        if a['c']!=b['c']:st['color '+b['c']].append(i)
        if b['k']=='b' and a['s']!=b['s']:st['shape '+(b['s'] or 'box')].append(i)
        if b['k']=='b' and a['b']!=b['b']:st['border '+b['b']].append(i)
        if b['k']=='t' and a['m']!=b['m']:st[b['m']].append(i)
    return L+[f'{ids(v)} {k}' for k,v in st.items()],home
def span(s):
    for p in s.split(','):
        a,_,b=p.partition('-');yield from range(int(a),int(b or a)+1)
def read(L,S):
    """Independent reader: rebuilds the agent's knowledge from the messages alone."""
    for l in L:
        if l.startswith('gone '):
            for i in span(l[5:]):S.pop(i)
        elif m:=re.match(r'move (\S+) ([+-]\d+),([+-]\d+)',l):
            for i in span(m[1]):S[i]['x']+=int(m[2]);S[i]['y']+=int(m[3])
        elif m:=re.match(r'\+(\d+) box (-?\d+),(-?\d+) (\d+)x(\d+) (\S+)(?: (?!border )([a-z]+))?(?: border (\w+))?(?: "(.*)"(?:=(\d+))?(?: (\w+))?)?$',l):
            i=int(m[1]);S[i]=dict(k='b',x=int(m[2]),y=int(m[3]),w=int(m[4]),h=int(m[5]),c=m[6],s=m[7] or '')
            if m[9] is not None:S[int(m[10] or i+1)]=dict(k='t',x=0,y=0,t=m[9],m=m[11] or 'plain',home=i)
        elif m:=re.match(r'\+(\d+) "(.*)" (-?\d+),(-?\d+)(?: (\w+))?$',l):S[int(m[1])]=dict(k='t',x=int(m[3]),y=int(m[4]),t=m[2],m=m[5] or 'plain')
        elif m:=re.match(r'(\d+) box (-?\d+),(-?\d+) (\d+)x(\d+)$',l):S[int(m[1])].update(x=int(m[2]),y=int(m[3]),w=int(m[4]),h=int(m[5]))
        elif m:=re.match(r'(\d+)="(.*)"$',l):S[int(m[1])]['t']=m[2]
        elif m:=re.match(r'([\d,-]+) shape (\w+)$',l):
            for i in span(m[1]):S[i]['s']='' if m[2]=='box' else m[2]
        elif m:=re.match(r'([\d,-]+) (color|border) (\S+)$',l):
            for i in span(m[1]):S[i][m[2][0]]=m[3]
        elif m:=re.match(r'([\d,-]+) (struck|underlined|plain)$',l):
            for i in span(m[1]):S[i]['m']=m[2]
        else:raise ValueError(l)
def agree(S,new):
    if set(S)!=set(new):return f'ids {sorted(set(S)^set(new))[:5]}'
    for i,b in new.items():
        a=S[i]
        for k in ('t','m') if b['k']=='t' else ('x','y','w','h','c','s'):
            if (a.get(k) if k!='t' else a['t'])!=(b[k].replace('"','”') if k=='t' else b[k]):return f'{i}.{k} {a.get(k)}!={b[k]}'
        if b['k']=='t' and 'home' not in a and (a['x'],a['y'])!=(b['x'],b['y']):return f'{i} position'
    return ''
old={};S={};prev=None;cprev=None;GR={};READ={};RAW={};DEC={};LAY=[];CV=[];A=None
def objects():
    """Raw drawing objects of all layers, decoding only layers whose picture or position changed."""
    O=[];F=[]
    for i,m in LAY:
        if DEC.get(i,(0,))[0]!=m:DEC[i]=(m,*decode(RAW[i],m))
        O+=[dict(o) for o in DEC[i][1]];F+=DEC[i][2]
    return O,F
def audit(Q):
    """Compare the cache with a forced full capture; then adopt the capture."""
    bad=[]
    for i,m,p in Q:
        b=pathlib.Path(p).read_bytes();full=decode(b,m)[0];mine=next((DEC[k][1] for k,_ in LAY if k==i),[])
        f=lambda O:sorted((o['kind'],round(o['x']),round(o['y']),round(o['w']),round(o['h']),o['text'] or '',str(o['style'])) for o in O)
        x,y=Counter(f(mine)),Counter(f(full))
        if x!=y:bad.append([i,list((x-y).elements())[:3],list((y-x).elements())[:3]])
    return bad
for l in sys.stdin:
    Q=json.loads(l)
    if 'goal' in Q:A=attend.Attention(Q['goal'],ids);continue
    if 'look' in Q:print(json.dumps(dict(signals=A.look(Q['look']) if A else [])),flush=True);continue
    if 'audit' in Q:print(json.dumps(dict(bad=audit(Q['audit']))),flush=True);continue
    fresh=0
    for i,m,p in Q['layers']:
        if p:RAW[i]=pathlib.Path(p).read_bytes();DEC.pop(i,None);fresh+=1
    LAY=[(i,m) for i,m,_ in Q['layers']];keep={i for i,_ in LAY};RAW={i:b for i,b in RAW.items() if i in keep};DEC={i:d for i,d in DEC.items() if i in keep}
    if Q.get('canvas') is not None:CV=Q['canvas']
    O,F=objects()
    C=conv(CV);O,BL=BD.update(O+C,fresh_id,grid.find(O+C,track.col)[0]);c={id(o) for o in C};C=[o for o in O if id(o) in c];O=[o for o in O if id(o) not in c]
    O,tg=tidy(O);O+=C;gs,O=grid.find(O,track.col);G=[];now={}
    for g in gs:
        k=grid.key(g)
        if k in GR:i,o=GR[k];G+=grid.diff(i,o,g)
        else:T.n+=1;i=T.n;G.append(grid.head(i,g)+grid.body(g))
        now[k]=(i,g)
    G=[f'REMOVE #{i}' for k,(i,_) in GR.items() if k not in now]+G;GR=now;grid.parse(G,READ);ok=READ=={i:g['cells'] for i,g in GR.values()}
    G=[re.sub(r'#(?=[0-9a-f]{6}\b)','',re.sub(r'^CELL #(\d+) row (\d+) column (\d+)',r'cell \1 r\2 c\3',re.sub(r'^GRID #',r'grid ',re.sub(r'^REMOVE #','gone grid ',z)))) for z in G]
    G+=BL;un=T.update(O);new={i:snap(o) for i,o in T.live.items()};why='';fid=next((i for i,o in T.live.items() if o is tg),None) if tg else None
    L,_=say(old,new,un)
    try:read(L,S);why=agree(S,new)
    except Exception as x:why=repr(x)
    old=new
    if fid!=prev:L.append(f'focus {fid or "none"}')
    car=Q.get('caret')
    if car and not tg and not A and car[1]!=cprev:L.append(f'focus at {car[0]},{car[1]}')
    cprev=car[1] if car and not tg else None
    prev=fid;whole=len('\n'.join(L+G))
    if A:n=len(L);L,w=A.update(new,T.live,fid,Q.get('at'),car);why=why or w
    if A and n and not L and not G:L=['only small visual changes, not listed; focus is '+('unchanged' if A.f else 'unknown')]
    print(json.dumps(dict(signals=L+G,whole=whole,decoded=fresh,flags=sorted(set(F)),lossless=ok and not why,why=why,shown=A.points() if A else None,
        typing=car,focused=A.f if A else None,
        boards=[dict(id=i,x=boards.mids(g['X']),y=boards.mids(g['Y']),cells=[[r+1,c+1,v] for (r,c),v in sorted(g['cells'].items())]) for i,g in BD.now.items()],
        grids=[dict(id=i,**{k:v for k,v in g.items() if k!='cells'}) for i,g in GR.values()],
        live=[dict(id=i,kind=o['kind'],text=o['text'],x=round(o['x'],1),y=round(o['y'],1),w=o['w'],h=o['h'],shape=o.get('shape')) for i,o in T.live.items()])),flush=True)
