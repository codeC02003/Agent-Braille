import {launch} from '../m1/cdp.mjs';
import {execFileSync} from 'node:child_process';
import {mkdirSync,rmSync,readFileSync,writeFileSync,readdirSync} from 'node:fs';
const here=new URL('.',import.meta.url).pathname,S=ms=>new Promise(r=>setTimeout(r,ms));
async function traced(c,fn){const ev=[];let done;const fin=new Promise(r=>done=r);
  c.on(m=>{if(m.method==='Tracing.dataCollected')ev.push(...m.params.value);if(m.method==='Tracing.tracingComplete'){if(m.params.dataLossOccurred)console.log('TRACE DATA LOSS');done()}});
  await c.send('Tracing.start',{transferMode:'ReportEvents',traceConfig:{recordMode:'recordUntilFull',traceBufferSizeInKb:400000,includedCategories:['mojom','toplevel','devtools.timeline'],excludedCategories:['*']}});
  await fn();await c.send('Tracing.end');await fin;ev.sort((a,b)=>a.ts-b.ts);
  const bins=new Map();let cur;for(const e of ev){const k=e.name==='TimeStamp'&&e.args?.data?.message;if(k){cur=new Set();bins.set(k,cur);continue}
    const i=e.args?.chrome_mojo_event_info;if(cur&&i?.mojo_interface_tag==='blink.mojom.WidgetHost')cur.add(i.ipc_hash)}return bins}
const at=async(c,mark,x,y,ms=50)=>{await c.send('Runtime.evaluate',{expression:`console.timeStamp('${mark}')`});await c.send('Input.dispatchMouseEvent',{type:'mouseMoved',x,y});await S(ms)};
// 1. calibrate: which message means "cursor changed" in this Chrome build
let c=await launch(new URL('cursorpage.html',import.meta.url).href),hash;
try{const b=await traced(c,async()=>{let i=0;for(const y of [70,170,270,370]){await at(c,'k'+i++,500,y,150);await at(c,'k'+i++,100,y,150)}});
  const h=[...new Set([...b.values()].flatMap(s=>[...s]))].filter(h=>[1,2,5,6,7].every(i=>b.get('k'+i).has(h))&&[3,4].every(i=>!b.get('k'+i).has(h)));
  if(h.length!==1)throw Error('calibration failed '+h);hash=h[0];console.log('cursor message',hash)}finally{await c.close()}
const all=[];
for(let seed=1;seed<=5;seed++){
  c=await launch(new URL('page.html?seed='+seed,import.meta.url).href,['--enable-gpu-benchmarking','--no-sandbox']);
  try{const d=here+'tmp/';
    const snap=async()=>{rmSync(d,{recursive:true,force:true});mkdirSync(d);
      await c.send('Runtime.evaluate',{awaitPromise:true,expression:'new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(0))))'});
      await c.send('Runtime.evaluate',{expression:`chrome.gpuBenchmarking.printToSkPicture(${JSON.stringify(d)})`});return Buffer.concat(readdirSync(d).sort().map(f=>readFileSync(d+f)))};
    await c.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:990,y:3});await S(100);
    const base=await snap(),same=base.equals(await snap());
    const objs=JSON.parse(execFileSync('python3',['objs.py',d+readdirSync(d)[0]],{cwd:here,maxBuffer:1e8}));
    const t=performance.now();
    const b=await traced(c,async()=>{for(const [i,o] of objs.entries()){await at(c,'b'+i,990,3);await at(c,'e'+i,o.x+4,o.y+o.h/2);o.hover=!base.equals(await snap())}});
    objs.forEach((o,i)=>{if(!b.has('e'+i))throw Error('lost mark '+i);o.cursor=b.get('e'+i).has(hash)});
    const msPer=(performance.now()-t)/objs.length;
    const truth=(await c.send('Runtime.evaluate',{expression:'truth',returnByValue:true})).result.value; // scoring only
    all.push({seed,deterministic:same,msPer,objs,truth});console.log('seed',seed,'objects',objs.length,'paint deterministic',same,'ms/element',msPer.toFixed(0));
  }finally{await c.close();rmSync(here+'tmp',{recursive:true,force:true})}}
writeFileSync(here+'results.json',JSON.stringify(all));
