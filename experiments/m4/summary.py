import json,statistics as S,sys
R=json.load(open(sys.argv[1]));M=S.mean
for u in('html','custom','canvas'):
    for m in('ab','abnf','abv','ax','shot'):
        q=[r for r in R if r['mode']==m and r['ui']==u]
        if q: print(f"{u:7}{m:5} solved {sum(r['ok'] for r in q):2}/{len(q):<3} actions {M(r['actions'] for r in q):4.1f} in {M(r['inTok'] for r in q):6.0f} out {M(r['outTok'] for r in q):5.0f} sec {S.median(r['sec'] for r in q):4.1f}")
q=[r for r in R if r['mode']=='ab' and r['ui']=='html' and r['task'] in('login','form','search')]
print(f"ablation pair: ab html same 9 tasks: solved {sum(r['ok'] for r in q)}/{len(q)} actions {M(r['actions'] for r in q or [{'actions':0}]):.1f} out {M(r['outTok'] for r in q or [{'outTok':0}]):.0f}")
f={k:sum(r.get('F',{}).get(k,0) for r in R if r['mode']=='ab') for k in('tp','fp','fn','tn')};print('focus',f)
for r in R:
    if not r['ok'] and r['mode']in('ab','abnf'): print('FAIL',r['ui'],r['mode'],r['task'],r['v'],r.get('end'),[x[-70:] for x in r['log']][:12])
