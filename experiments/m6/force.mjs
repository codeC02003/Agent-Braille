// Which nudge makes Chrome re-send a picture for every painted layer? Sandbox on, no model.
import {launch} from '../m1/cdp.mjs';
const W=ms=>new Promise(r=>setTimeout(r,ms));
const N={dark:async(c,w)=>{await c.send('Emulation.setAutoDarkModeOverride',{enabled:true});await w();await c.send('Emulation.setAutoDarkModeOverride',{enabled:false});await w()},
 scale:async(c,w)=>{for(const d of[1.25,1]){await c.send('Emulation.setDeviceMetricsOverride',{width:1000,height:700,deviceScaleFactor:d,mobile:false});await w()}},
 print:async(c,w)=>{await c.send('Emulation.setEmulatedMedia',{media:'print'});await w();await c.send('Emulation.setEmulatedMedia',{media:''});await w()},
 vision:async(c,w)=>{await c.send('Emulation.setEmulatedVisionDeficiency',{type:'achromatopsia'});await w();await c.send('Emulation.setEmulatedVisionDeficiency',{type:'none'});await w()}};
const U={todo:'../m5/apps/todo/index.html',calc:'../m5/apps/calc/index.html',pixel:'../m5/apps/pixel/index.html',layers:'../m5/layers.html',style:'../m5/style.html'};
const jobs=Object.keys(U).flatMap(a=>Object.keys(N).map(n=>[a,n]));
await Promise.all([1,2,3,4,5].map(async()=>{for(let j;j=jobs.shift();){const[a,n]=j;const c=await launch('about:blank',['--host-resolver-rules=MAP * ~NOTFOUND']);try{let E=[],fin,lt=[];
 c.on(m=>{if(m.method==='Tracing.dataCollected')E.push(...m.params.value);if(m.method==='Tracing.tracingComplete')fin();if(m.method==='LayerTree.layerTreeDidChange'&&m.params.layers)lt=m.params.layers});
 await c.send('Emulation.setDeviceMetricsOverride',{width:1000,height:700,deviceScaleFactor:1,mobile:false});const ld=new Promise(r=>c.on(m=>m.method==='Page.loadEventFired'&&r()));await c.send('Page.navigate',{url:new URL(U[a],import.meta.url).href});await ld;await W(700);
 await c.send('DOM.enable');await c.send('LayerTree.enable');const w=()=>c.send('Runtime.evaluate',{expression:'new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(0))))',awaitPromise:true});
 const R=[];for(let k=0;k<2;k++){E=[];const t=performance.now();await c.send('Tracing.start',{transferMode:'ReportEvents',traceConfig:{includedCategories:['disabled-by-default-cc.debug.display_items']}});await N[n](c,w);const d=new Promise(r=>fin=r);await c.send('Tracing.end');await d;const ms=Math.round(performance.now()-t);
 const rp=new Set(E.filter(e=>e.name==='process_name'&&e.args.name==='Renderer').map(e=>e.pid)),L=E.filter(e=>e.name.startsWith('cc::DisplayItemList')&&rp.has(e.pid)&&e.args.snapshot?.skp64).map(e=>e.args.snapshot.params.layer_rect.join());
 const need=lt.filter(l=>l.paintCount>0).map(l=>l.width+'x'+l.height);R.push(`${ms}ms need ${need.join(' ')} | sent ${L.join(' ; ')}`)}console.log(a.padEnd(6),n.padEnd(6),R[1])}catch(x){console.log(a,n,'ERR',x.message)}finally{await c.close()}}}));process.exit()
