"""stdin JSON {dir, canvas:[...]} -> stdout JSON {signals, live, focus}. argv[1]=focus|nofocus"""
import sys,json,pathlib;sys.path.insert(0,str(pathlib.Path(__file__).parent.parent/'m1'))
from decode import decode
from track import Tracker
T=Tracker(rich=True);useF=sys.argv[1]=='focus';prev=None
def conv(cs):
    out=[]
    for c in cs:
        col=tuple(int(c['c'][i:i+2],16) for i in(1,3,5))+(255,)
        if 't' in c: out.append(dict(kind='text',x=c['x'],y=c['y'],w=c['w'],h=c['h'],text=c['t'],style=(col,14)));continue
        box=(c['x'],c['y'],c['w'],c['h']);s=next((o for o in out if o['kind']=='rect' and all(abs(a-b)<=1 for a,b in zip(o['box'],box))),None)
        if s: s['style']+=((col,c['s']),)
        else: out.append(dict(kind='rect',x=box[0],y=box[1],w=box[2],h=box[3],box=box,text=None,round=False,style=((col,c['s']),)))
    return out
def target(o,objs):
    """A stroke-only outline 1.2-6px outside another box is a focus ring around it."""
    if o['kind']!='rect' or any(s!=1 for _,s in o['style']): return None
    for r in objs:
        if r is not o and r['kind']=='rect':
            d=(r['x']-o['x'],r['y']-o['y'],o['x']+o['w']-r['x']-r['w'],o['y']+o['h']-r['y']-r['h'])
            if all(1.2<=z<=6 for z in d): return r
for l in sys.stdin:
    q=json.loads(l);O=[]
    for f in sorted(pathlib.Path(q['dir']).glob('*.skp')): O+=decode(f.read_bytes())[0]
    O+=conv(q.get('canvas') or []);tg=None
    if useF:
        rings=[(o,t) for o in O if (t:=target(o,O))]
        if rings: tg=rings[0][1];O=[o for o in O if not any(o is r for r,_ in rings)]
    s=T.update(O);fid=next((k for k,o in T.live.items() if o is tg),None) if tg else None
    if useF and fid!=prev: s.append(f'FOCUS #{fid}' if fid else 'FOCUS none')
    prev=fid
    print(json.dumps(dict(signals=s,focus=[tg[k] for k in 'xywh'] if tg else None,live=[dict(id=k,kind=o['kind'],text=o['text'],x=o['x'],y=o['y'],w=o['w'],h=o['h']) for k,o in T.live.items()])),flush=True)
