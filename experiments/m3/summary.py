import json,statistics as S,sys
R=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'results.json'))
for m in('ab','ax','shot'):
    q=[r for r in R if r['mode']==m];n=len(q);turns=sum(len(r['log']) for r in q)
    print(f"{m:5} solved {sum(r['ok'] for r in q)}/{n} actions/run {S.mean(r['actions'] for r in q):.1f} input tok/run {S.mean(r['inTok'] for r in q):.0f} output tok/run {S.mean(r['outTok'] for r in q):.0f} sec/run median {S.median(r['sec'] for r in q):.1f} capture ms/obs {sum(r['obsMs'] for r in q)/max(1,turns):.0f} obs bytes/run {S.mean(r['obsBytes'] for r in q):.0f} bad replies {sum(r['badReplies'] for r in q)} errors {sum('error' in r for r in q)}")
print('total cost $%.3f'%sum(r.get('cost') or 0 for r in R))
for r in R:
    if not r['ok']: print('\nFAIL',r['mode'],r['task'],r['v'],r.get('end'),r.get('error',''),[x[-160:] for x in r['log']])
