// Scripted agent: sees ONLY the Agent Braille live map. Checks that every task is solvable from paint.
import {open,TASKS} from './env.mjs';
const jobs=TASKS.flatMap(t=>[0,1,2].flatMap(v=>['html','custom','canvas'].map(u=>[t,v,u]))),res=[],T0=performance.now();
async function run(t,v,u){const e=await open(t,v,'ab',u);let o,acts=0,ms=[],bytes=[],fl=new Set(),ly=0;
  const look=async()=>{o=await e.observe();ms.push(o.ms);bytes.push(o.text.length);};
  const txt=(s,y)=>{const m=o.live.filter(x=>x.kind=='text'&&x.text==s&&(y===undefined||Math.abs(x.y-y)<8));if(!m.length)throw Error(`no text "${s}"; saw ${o.live.filter(x=>x.text).map(x=>x.text)}`);return m[0]};
  const go=async(x,y)=>{acts++;await e.click(x,y);await look()},hit=(s,y)=>{const a=txt(s,y);return go(a.x+4,a.y-4)};
  const field=async(l,s)=>{const a=txt(l),b=o.live.filter(r=>r.kind=='rect'&&r.w>150&&r.w<300&&r.x>a.x&&r.y<a.y&&r.y+r.h>a.y-4)[0];if(!b)throw Error('no box for '+l);await go(b.x+10,b.y+b.h/2);acts++;await e.type(s);await look()};
  const box=l=>{const a=txt(l);return go(a.x-20,a.y-5)},g=e.goal,q=[...g.matchAll(/"([^"]+)"/g)].map(m=>m[1]);
  try{await look();
    if(t=='login'){await field('Username',q[0]);await field('Password',q[1]);await hit('Sign in')}
    if(t=='search'){await field('Search products',q[0]);await hit('Search');await hit('View',txt('$18.00').y)}
    if(t=='form'){await field('Full name',q[0]);await field('City',q[1]);await box(q[2]);await box('I accept the terms');await hit('Submit')}
    if(t=='cart'){const m=g.match(/of (.+) to (\d) and remove (.+)\. Then/);for(let i=1;i<+m[2];i++)await hit('+',txt(m[1]).y);await hit('Remove',txt(m[3]).y);await hit('Checkout')}
    if(t=='settings'){await hit(g.match(/the (\w+) section/)[1]);await box(q[0]);await hit('Save changes')}
    res.push({u,F:e.F,t,v,ok:await e.score(),acts,ms:Math.max(...ms),first:bytes[0],later:Math.max(...bytes.slice(1)),ly,fl:[...fl]})
  }catch(x){res.push({u,F:e.F,t,v,ok:false,err:x.message.slice(0,300),fl:[...fl]})}finally{await e.close()}}
await Promise.all([0,1,2,3].map(async()=>{for(let j;j=jobs.shift();)await run(...j)}));
for(const r of res)if(!r.ok)console.log(JSON.stringify(r));
for(const u of ['html','custom','canvas']){const q=res.filter(r=>r.u==u),s=k=>q.reduce((a,r)=>a+r.F[k],0);console.log(u,'solved',q.filter(r=>r.ok).length+'/'+q.length,'focus tp/fp/fn/tn',s('tp'),s('fp'),s('fn'),s('tn'))}