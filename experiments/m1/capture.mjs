// Records one .skp per frame (module input) and truth.json (DOM; used ONLY by score.py).
import {launch} from './cdp.mjs';
import {mkdirSync,rmSync,writeFileSync} from 'node:fs';
const root=new URL('frames/',import.meta.url).pathname;rmSync(root,{recursive:true,force:true});mkdirSync(root);
const steps=[['start',''],['move','step.move()'],['remove','step.remove()'],['insert','step.insert()'],
 ['retext',"l6.textContent='Preferences'"],
 ['dup_add',"add('div','l','d0',600,20,'Edit');add('div','l','d1',600,60,'Edit')"],
 ['dup_nudge',"d0.style.top='30px';d1.style.top='70px'"],
 ['dup_shift',"d0.style.top='70px';d1.style.top='110px'"]];
const TRUTH=`(()=>{const cx=document.createElement('canvas').getContext('2d');return [...document.querySelectorAll('.l,.r,.b')].flatMap(e=>{
 const q=e.getBoundingClientRect(),o=[];if(!e.matches('.l'))o.push({dom:e.id,kind:'rect',x:q.x,y:q.y,w:q.width,h:q.height});
 if(e.textContent){const g=document.createRange();g.selectNodeContents(e);const t=g.getBoundingClientRect();cx.font=getComputedStyle(e).font;
  o.push({dom:e.id,kind:'text',text:e.textContent,x:t.x,y:t.y+cx.measureText('x').fontBoundingBoxAscent})}return o})})()`;
const c=await launch(new URL('page.html',import.meta.url).href,['--enable-gpu-benchmarking','--no-sandbox']);
const ev=async(e)=>{const r=await c.send('Runtime.evaluate',{expression:e,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value};
const truth=[];
try{for(const [i,[name,js]] of steps.entries()){
  if(js)await ev(js+';0');
  await ev('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(0))))');
  const d=`${root}${i}/`;mkdirSync(d);const t=performance.now();
  await ev(`chrome.gpuBenchmarking.printToSkPicture(${JSON.stringify(d)});0`);
  truth.push({name,captureMs:performance.now()-t,objects:await ev(TRUTH)});
}}finally{await c.close()}
writeFileSync(root+'truth.json',JSON.stringify(truth));
