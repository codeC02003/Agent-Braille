import json,statistics as st
R=json.load(open('m10/results.json'))
for m in('ab','shot'):
    r=[x for x in R if x['mode']==m];n=len(r);print(m,sum(x['ok'] for x in r),'/',n,'in',round(st.mean(x['inTok'] for x in r)),'out',round(st.mean(x['outTok'] for x in r)),'act',round(st.mean(x['actions'] for x in r),2),'sec',round(st.mean(x['sec'] for x in r),1),'cost',round(sum(x.get('cost') or 0 for x in r),4),'err',[x['error'] for x in r if x.get('error')])
for t in dict.fromkeys(x['task'] for x in R):print(t,{m:(sum(x['ok'] for x in R if x['task']==t and x['mode']==m),round(st.mean(x['inTok'] for x in R if x['task']==t and x['mode']==m))) for m in('ab','shot')})
for x in R:
    if not x['ok']:print('##',x['task'],x['mode'],x['actions'],x.get('end'),[str(l)[:34] for l in x['log']][:9],[o[:90].replace('\n',' / ') for o in x['obs'][1:5]] if x['mode']=='ab' else '')
