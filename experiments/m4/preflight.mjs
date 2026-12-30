import {launch} from '../m1/cdp.mjs';import {execFileSync} from 'node:child_process';import {mkdtempSync,readdirSync,rmSync} from 'node:fs';import {tmpdir} from 'node:os';import {join} from 'node:path';
const V={default:[],noGpuCanvas:['--disable-accelerated-2d-canvas'],noGpu:['--disable-gpu']};
await Promise.all(Object.entries(V).flatMap(([n,x])=>['idle','redraw-same-frame'].map(async when=>{const d=mkdtempSync(join(tmpdir(),'abcv-'));
 const c=await launch(new URL('canvas.html',import.meta.url).href,['--enable-gpu-benchmarking','--no-sandbox',...x]);
 try{await new Promise(r=>setTimeout(r,500));const p=`chrome.gpuBenchmarking.printToSkPicture(${JSON.stringify(d)})`;
  const r=await c.send('Runtime.evaluate',{awaitPromise:true,expression:when==='idle'?p+';0':`new Promise(r=>requestAnimationFrame(()=>{draw();${p};r(0)}))`});if(r.exceptionDetails)throw Error('eval');
  const o=execFileSync('python3',['pre.py',d]).toString().trim();console.log(`${n} / ${when}: ${o}`)}catch(e){console.log(n,when,'ERR',String(e.stderr||e.message).slice(-250))}finally{await c.close();rmSync(d,{recursive:true,force:true})}})));
