// Boards, look-alikes and named figures, each on its own page. Reads only what the agent is told; the page's own truth is used for scoring. No model.
import {open} from './env.mjs';const U=n=>new URL('shapes.html',import.meta.url).href+'#'+n;let bad=0,n=0;const out=[];
const YES=['gradient3','repeat10','striped','svglines','svgpath','borders','divs','table','canvas3','canvasloop'],NO=['no_text','no_frame','no_uneven','no_plus','no_page','no_rounded'],FIG=['figures','canvasfig'];
const axis=s=>{const m=s.match(/^(-?\d+) to (-?\d+) step ([\d.]+)$/);if(!m)return s.split(' ').map(Number);const k=Math.round((m[2]-m[1])/m[3]);return Array.from({length:k+1},(_,i)=>+m[1]+i*m[3])};
const read=t=>[...t.matchAll(/^board (\d+): (\d+) columns x (\d+) rows, cell centres x (.*?), y (.*?); (.*)$/gm)].map(m=>({id:m[1],c:+m[2],r:+m[3],x:axis(m[4]),y:axis(m[5]),rest:m[6]}));
const Q=[...YES,...NO,...FIG].flatMap(k=>[[k,''],[k,'Place a mark on the board']]);
await Promise.all([0,1,2,3].map(async()=>{for(let j;j=Q.shift();){const [k,goal]=j,L=[],ok=(what,v,x='')=>{n++;if(!v)bad++;L.push((v?'pass ':'FAIL ')+what+(v?'':' '+x))};let e;try{e=await open(U(k),'ab','',{goal});let o=await e.observe();const T=await e.ev('truth()'),b=read(o.text);ok('reader',!o.why,o.why);
 if(NO.includes(k))ok('no board',!/^board/m.test(o.text),o.text.slice(0,300));
 else if(T.f)for(const [s,x,y] of T.f){const c=goal?null:o.live.find(l=>l.shape===s&&Math.abs(l.x+l.w/2-x)<=4&&Math.abs(l.y+l.h/2-y)<=4);ok(s+'@'+x,goal?new RegExp(' '+s+'\\b').test(o.text):c,o.live.filter(l=>Math.abs(l.x+l.w/2-x)<30&&Math.abs(l.y+l.h/2-y)<30).map(l=>[l.shape,l.x,l.y,l.w,l.h]).join('/'))}
 else{ok('one board',b.length===1,o.text.slice(0,300));const g=b[0];if(g){ok('size',g.c===T.c&&g.r===T.r,`${g.c}x${g.r}`);const off=Math.max(...T.x.map((v,i)=>Math.abs(v-g.x[i])),...T.y.map((v,i)=>Math.abs(v-g.y[i])));ok('centres within 3 px',off<=3,off);ok('empty',g.rest==='all empty',g.rest);
  await e.ev(`put(1,1,'X')`);o=await e.observe();ok('X in r2c2',new RegExp(`^board ${g.id} r2c2 "X"$`,'m').test(o.text),o.text);await e.ev(`put(${T.c-1},0,'O')`);o=await e.observe();ok('ring in the corner',new RegExp(`^board ${g.id} r1c${T.c} ring`,'m').test(o.text),o.text);
  const a=await e.audit();ok('matches full capture',!a.bad.length&&!a.miss,JSON.stringify(a).slice(0,200));if(!goal)L.push('  '+(o.text.length)+' chars later')}}
 ok('everything decoded',!o.flags?.length&&!e.warn.length,o.flags+' '+e.warn)}catch(x){ok('run',false,x.message)}finally{await e?.close()}out.push([k+(goal?' (goal)':''),L])}}));
for(const [k,L] of out.sort((a,b)=>a[0]<b[0]?-1:1)){const f=L.filter(l=>!l.startsWith('pass'));console.log(k.padEnd(20),L.filter(l=>l.startsWith('pass')).length+' pass',f.join(' | '))}
console.log(n-bad,'of',n,bad?'- '+bad+' FAILED':'all passed');process.exit(bad?1:0)
