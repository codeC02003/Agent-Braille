"""stdin JSON {lists:[{path,m}], canvas:[...]} -> stdout {signals, live, flags}. Same signal language as M4."""
import sys,json,pathlib;sys.path.insert(0,str(pathlib.Path(__file__).parent));sys.path.insert(1,str(pathlib.Path(__file__).parent.parent/'m1'))
from decode import decode
import track,grid
H=track.hungarian
class Tracker(track.Tracker):
    """Pins objects that did not move first, so thousands of canvas cells stay fast; the rest use the M1 matcher."""
    def update(s,objs):
        key=lambda o:(o['kind'],round(o['x']),round(o['y']),round(o['w']),round(o['h']),o['text'])
        at={}
        for j,o in enumerate(objs):at.setdefault(key(o),[]).append(j)
        pin={};cols=[]
        for k,o in s.live.items():
            l=at.get(key(o))
            if l:
                j=l.pop(0);pin[k]=objs[j];objs[j]=None
                if o['kind']=='rect' and track.col(o)!=track.col(pin[k]):cols.append(f'COLOR #{k} {track.col(pin[k])}')
        s.live={k:o for k,o in s.live.items() if k not in pin};rest=[o for o in objs if o];out=s.fast(rest) if not s.live or not rest or max(len(s.live),len(rest))>250 else super().update(rest)
        s.live.update(pin);s.live=dict(sorted(s.live.items()));return out+cols
    def new(s,objs):
        out=[]
        for b in objs:
            s.n+=1;s.live[s.n]=b
            out.append(f'CREATE #{s.n} '+(f'TEXT "{b["text"]}" {b["x"]:g} {b["y"]:g}' if b['kind']=='text' else f'RECT {b["x"]:g} {b["y"]:g} {b["w"]:g} {b["h"]:g} {track.col(b)}'))
        return out
    def fast(s,objs):
        """Nothing to match, or too many changes at once for the cubic matcher: replace."""
        out=[f'REMOVE #{k}' for k in s.live];s.live={};return out+s.new(objs)
def marks(O):
    """Thin lines drawn along a text become a mark on that text: struck (through it) or underlined (below it)."""
    tx=[o for o in O if o['kind']=='text'];drop=set()
    for o in O:
        if o['kind']!='rect' or o['h']>3 or o['w']<4:continue
        for t in tx:
            z=t['style'][1] or 14;up=t['y']-(o['y']+o['h']/2)
            if abs(o['x']-t['x'])<=3 and o['w']<=t['w']+4 and -.35*z<=up<=.55*z:t['mark']='struck' if up>.12*z else 'underlined';drop.add(id(o));break
    return [o for o in O if id(o) not in drop]
hexc=lambda o:'#%02x%02x%02x'%o['style'][0][:3]
T=Tracker(rich=True);prev=None
def conv(cs):
    out={}
    for c in cs:
        v=c['c'];col=(0,0,0,255)
        if v[0]=='#':col=tuple(int(v[i:i+2],16) for i in(1,3,5))+(255,)
        elif v.startswith('rgba'):
            z=v[5:-1].split(',');col=tuple(int(q) for q in z[:3])+(round(float(z[3])*255),)
        if not col[3]:continue
        if 't' in c:out[('t',c['x'],c['y'],c['t'])]=dict(kind='text',x=round(c['x'],1),y=round(c['y'],1),w=c['w'],h=c['h'],text=c['t'],style=(col,14));continue
        b=(c['x'],c['y'],c['w'],c['h']);k=tuple(round(z) for z in b)
        if k in out:out[k]['style']+=((col,c['s']),)
        else:out[k]=dict(kind='rect',x=round(b[0],1),y=round(b[1],1),w=round(b[2],1),h=round(b[3],1),box=b,text=None,round=False,style=((col,c['s']),))
    return list(out.values())
def target(o,objs):
    if o['kind']!='rect' or any(s!=1 for _,s in o['style']):return None
    for r in objs:
        if r is not o and r['kind']=='rect':
            d=(r['x']-o['x'],r['y']-o['y'],o['x']+o['w']-r['x']-r['w'],o['y']+o['h']-r['y']-r['h'])
            if all(1.2<=z<=6 for z in d):return r
GR={};READ={}
for l in sys.stdin:
    q=json.loads(l);O=[];F=[]
    for f in q['lists']:
        a,g=decode(pathlib.Path(f['path']).read_bytes(),f['m']);O+=a;F+=g
    rings=[(o,t) for o in O if (t:=target(o,O))];tg=rings[0][1] if rings else None;O=[o for o in O if not any(o is r for r,_ in rings)]+conv(q.get('canvas') or [])
    O=marks(O);before=dict(T.live)
    gs,O=grid.find(O,track.col);gone=[];now={}
    for g in gs:
        k=grid.key(g)
        if k in GR:i,old=GR[k];gone+=grid.diff(i,old,g)
        else:T.n+=1;i=T.n;gone.append(grid.head(i,g)+grid.body(g))
        now[k]=(i,g)
    gone=[f'REMOVE #{i}' for k,(i,_) in GR.items() if k not in now]+gone;GR=now;grid.parse(gone,READ);lossless=READ=={i:g['cells'] for i,g in GR.values()}
    s=T.update(O)+gone
    for i,o in T.live.items(): # text state a person would notice: strike/underline and colour changes
        if o['kind']!='text':continue
        a=before.get(i);m=o.get('mark')
        if (a.get('mark') if a else None)!=m:s.append(f'MARK #{i} {m or "none"}')
        if a and hexc(a)!=hexc(o):s.append(f'COLOR #{i} {hexc(o)}')
    fid=next((k for k,o in T.live.items() if o is tg),None) if tg else None
    if fid!=prev:s.append(f'FOCUS #{fid}' if fid else 'FOCUS none')
    prev=fid
    print(json.dumps(dict(signals=s,lossless=lossless,grids=[dict(id=i,**{k:v for k,v in g.items() if k!='cells'}) for i,g in GR.values()],flags=sorted(set(F)),focus=[tg[k] for k in 'xywh'] if tg else None,live=[dict(id=k,kind=o['kind'],text=o['text'],x=o['x'],y=o['y'],w=o['w'],h=o['h'],c=track.col(o) if o['kind']=='rect' else None) for k,o in T.live.items()])),flush=True)
