"""stdin: directory of .skp layers -> stdout: JSON {signals, objects(live), flags}. Paint only."""
import sys,json,pathlib;sys.path.insert(0,str(pathlib.Path(__file__).parent.parent/'m1'))
from decode import decode
from track import Tracker
t=Tracker(rich=True)
for l in sys.stdin:
    O=[];F=[];fs=sorted(pathlib.Path(l.strip()).glob('*.skp'))
    for f in fs: o,g=decode(f.read_bytes());O+=o;F+=[x for x in g if not x.startswith('ambiguous')]
    s=t.update(O)
    print(json.dumps(dict(signals=s,layers=len(fs),flags=sorted(set(F)),live=[dict(id=k,kind=o['kind'],text=o['text'],x=o['x'],y=o['y'],w=o['w'],h=o['h']) for k,o in t.live.items()])),flush=True)
