"""Rules fixed before results. >0 clickable, <0 not, 0 abstain (counts as a recall miss if clickable)."""
import json
D=json.load(open('results.json'));P=[];hv=cu=0
for d in D:
    for t in d['truth']:
        o=[o for o in d['objs'] if abs(o['x']-t['x'])<=5 and abs(o['y']-t['y'])<=5]
        assert len(o)==1; P.append((o[0],t)); hv+=o[0]['hover']==bool(t['h']); cu+=o[0]['cursor']==t['hand']
print(f'n={len(P)} hover sensed {hv}/{len(P)} cursor sensed {cu}/{len(P)}')
st=lambda o:1 if o['round'] else -1
hh=lambda o:.5 if o['hover'] else -.5
cc=lambda o:2 if o['cursor'] else -2
M={'1 static':st,'2 static+hover':lambda o:st(o)+hh(o),'3 +cursor':lambda o:st(o)+hh(o)+cc(o),'cursor only':cc}
for sub,f in (('all',lambda t:1),('identical pairs',lambda t:t['pair']),('others',lambda t:not t['pair'])):
    print('--',sub)
    for n,m in M.items():
        q=[(m(o),t['click']) for o,t in P if f(t)];tp=sum(s>0 and k for s,k in q);fp=sum(s>0 and not k for s,k in q);fn=sum(s<=0 and k for s,k in q)
        print(f'{n:15} precision {tp/(tp+fp):.1%} recall {tp/(tp+fn):.1%} accuracy {sum((s>0)==bool(k) and s!=0 for s,k in q)/len(q):.1%} abstain {sum(s==0 for s,_ in q)}')
a=[((st(o)>0)==(cc(o)>0),(cc(o)>0)==bool(t['click'])) for o,t in P]
for v,n in ((True,'paint agrees with cursor'),(False,'paint conflicts')):
    x=[c for g,c in a if g==v];print(n,f'{sum(x)}/{len(x)} correct = {sum(x)/len(x):.1%}')
