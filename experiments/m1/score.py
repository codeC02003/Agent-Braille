import json,time,pathlib,math
from decode import decode
from track import Tracker
R=pathlib.Path(__file__).parent/'frames';T=json.loads((R/'truth.json').read_text())
tr=Tracker();owner={};sw=0;tot={'text':[0,0],'rect':[0,0]};err=[];extra=0
for i,f in enumerate(T):
    fs=sorted((R/str(i)).glob('*.skp'));raw=[x.read_bytes() for x in fs]
    t=time.perf_counter();objs=[];fl=[]
    for b in raw:o,g=decode(b);objs+=o;fl+=g
    sig=tr.update(objs);ms=(time.perf_counter()-t)*1e3
    left=dict(tr.live);bad=[]
    for g in f['objects']:
        c=[(math.hypot(o['x']-g['x'],o['y']-g['y']),k) for k,o in left.items() if o['kind']==g['kind'] and (o['text']==g['text'] if g['kind']=='text' else abs(o['w']-g['w'])<=2 and abs(o['h']-g['h'])<=2)]
        tot[g['kind']][1]+=1
        d,k=min(c,default=(1e9,0))
        if d>5: bad.append(('missed',g['dom'],g['kind']));continue
        tot[g['kind']][0]+=1;err.append(d);left.pop(k)
        key=(g['dom'],g['kind'])
        if key in owner and owner[key]!=k: sw+=1;bad.append(('id-switch',key,owner[key],k))
        owner[key]=k
    extra+=len(left)
    print(f"\n[{f['name']}] files={len(raw)} skp={sum(map(len,raw))}B capture={f['captureMs']:.0f}ms decode+track={ms:.1f}ms signals={len(sig)} ({len(chr(10).join(sig))}B) unmatched_objs={len(left)}")
    for s in (sig if i else sig[:4]+['...']): print('  ',s)
    if bad: print('   PROBLEMS',bad)
    if fl: print('   flags',{x:fl.count(x) for x in set(fl)})
print('\nrecovery',{k:f'{a}/{b}' for k,(a,b) in tot.items()},f'max position error {max(err):.2f}px','identity switches',sw,'unmatched(all frames)',extra)
