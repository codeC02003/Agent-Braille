// Event-driven capture. One full capture at the start; afterwards Chrome's own paint events say which layers changed.
// Sandbox ON, throwaway profile, no network unless offline=false. Modes: ab | shot
import {launch} from '../m1/cdp.mjs';import {spawn} from 'node:child_process';import {createInterface} from 'node:readline';
import {mkdtempSync,rmSync,readFileSync,writeFileSync} from 'node:fs';import {tmpdir} from 'node:os';import {join} from 'node:path';
const S=ms=>new Promise(r=>setTimeout(r,ms));
export async function open(url,mode,setup='',{goal='',offline=true}={}){
  const c=await launch('about:blank',offline?['--host-resolver-rules=MAP * ~NOTFOUND']:[]);if(offline){await c.send('Network.enable');await c.send('Network.setBlockedURLs',{urls:['http://*','https://*','ws://*','wss://*']})}
  await c.send('Emulation.setDeviceMetricsOverride',{width:1000,height:700,deviceScaleFactor:1,mobile:false});
  const ev=async e=>{const r=await c.send('Runtime.evaluate',{expression:e,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description);return r.result.value};
  const wait=()=>ev('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(0))))');
  let lt=[],E=[],fin=null,tick=0;const warn=[],stats={looks:0,full:0,skipped:0,pictures:0};
  c.on(m=>{if(m.method==='LayerTree.layerTreeDidChange'&&m.params.layers){lt=m.params.layers;tick=performance.now()}if(m.method==='Tracing.dataCollected')for(const e of m.params.value)E.push(e);if(m.method==='Tracing.tracingComplete')fin?.();if(m.method==='Page.javascriptDialogOpening')c.send('Page.handleJavaScriptDialog',{accept:true})});
  if(setup)await c.send('Page.addScriptToEvaluateOnNewDocument',{source:setup});
  if(mode==='ab')await c.send('Page.addScriptToEvaluateOnNewDocument',{source:readFileSync(new URL('adapter.js',import.meta.url),'utf8')});
  const ld=new Promise(r=>c.on(m=>m.method==='Page.loadEventFired'&&r()));await c.send('Page.navigate',{url});await ld;
  const dir=mkdtempSync(join(tmpdir(),'ab10-'));let py,lines,n=0;const pic=new Map(),got=new Map(),base=new Map();let drop=false,sig='',cvV=-1,cvC=[],last=null,at=null;
  const ask=async q=>{py.stdin.write(JSON.stringify(q)+'\n');const l=await lines.next();if(l.done)throw Error('decoder died');return JSON.parse(l.value)};
  const start=()=>c.send('Tracing.start',{transferMode:'ReportEvents',traceConfig:{recordMode:'recordContinuously',excludedCategories:['*'],includedCategories:['disabled-by-default-devtools.timeline','disabled-by-default-cc.debug.display_items']}});
  // Ends the running trace, starts the next one, and returns the newest picture of each layer that Chrome repainted.
  const cut=async()=>{const done=new Promise(r=>fin=r);await c.send('Tracing.end');await done;let X=E;E=[];await start();if(drop){X=[];drop=false}
    const U=X.filter(e=>e.name==='UpdateLayer'&&e.ph==='X'),out=new Map();
    for(const e of X.filter(e=>e.args?.snapshot?.skp64).sort((a,b)=>a.ts-b.ts)){const u=U.find(u=>u.pid===e.pid&&u.tid===e.tid&&u.ts<=e.ts&&e.ts<=u.ts+u.dur);if(!u)continue;const id=String(u.args.layerId);out.set(id,{b:e.args.snapshot.skp64,r:e.args.snapshot.params.layer_rect});got.set(id,(got.get(id)||0)+1)}
    return out};
  const rebase=()=>{for(const l of lt)base.set(l.layerId,l.paintCount-(got.get(l.layerId)||0))};
  const nudge=async hard=>{await c.send('Emulation.setAutoDarkModeOverride',{enabled:true});await wait();await c.send('Emulation.setAutoDarkModeOverride',{enabled:false});await wait();
    if(hard){await c.send('Overlay.enable');await c.send('Overlay.highlightRect',{x:0,y:0,width:1,height:1,color:{r:0,g:0,b:0,a:0}});await wait();await c.send('Overlay.hideHighlight');await wait()}};
  const full=async()=>{stats.full++;for(let k=0;k<4;k++){await nudge(k>0||!lt.length);const p=await cut();for(let i=0;i<10&&!lt.length;i++)await S(50);for(const [i,q] of p)pic.set(i,{...q,fresh:true});if(lt.length&&lt.every(l=>!l.paintCount||pic.has(l.layerId))){rebase();return p}}warn.push('a layer never sent its picture');rebase();return new Map()};
  const T=l=>{const t=l.transform||[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],x=l.offsetX,y=l.offsetY;return[t[0],t[1],t[4],t[5],t[0]*x+t[4]*y+t[12],t[1]*x+t[5]*y+t[13]]};
  const place=(l,r)=>{const m=T(l);return[m[0],m[1],m[2],m[3],m[0]*r[0]+m[2]*r[1]+m[4],m[1]*r[0]+m[3]*r[1]+m[5]]};
  const file=b=>{const f=join(dir,n+++'.skp');writeFileSync(f,Buffer.from(b,'base64'));return f};
  // Chrome draws the text cursor as a thin layer of its own; it is there exactly while a field accepts typing.
  const caret=()=>{const l=lt.filter(l=>l.width>0&&l.width<=3&&l.height>=8&&l.height<=80&&!pic.has(l.layerId)).pop();if(!l)return null;const m=T(l);return[Math.round(m[4]),Math.round(m[5]+l.height*m[3]/2)]};
  const drawn=()=>lt.filter(l=>l.width&&l.height&&pic.has(l.layerId));
  if(mode==='ab'){await c.send('DOM.enable');await c.send('LayerTree.enable');await start();py=spawn('python3',[new URL('server.py',import.meta.url).pathname],{stdio:['pipe','pipe','inherit']});lines=createInterface({input:py.stdout})[Symbol.asyncIterator]();if(goal)py.stdin.write(JSON.stringify({goal})+'\n')}
  async function sense(){
    if(!last)await full();else{for(const [i,q] of await cut())pic.set(i,{...q,fresh:true});
      // More paints than pictures means an update fell between two traces: capture everything once.
      if(lt.some(l=>l.width&&l.height&&l.paintCount-(base.get(l.layerId)||0)>(got.get(l.layerId)||0)))await full()}
    const live=new Set(lt.map(l=>l.layerId));for(const i of pic.keys())if(!live.has(i))pic.delete(i);
    const D=drawn(),layers=D.map(l=>{const p=pic.get(l.layerId),f=p.fresh?file(p.b):null;if(f)stats.pictures++;p.fresh=false;return[l.layerId,place(l,p.r),f]});
    const raw=await ev(`__abCanvas(${cvV})`);if(raw){const j=JSON.parse(raw);cvV=j.V;cvC=j.C}
    const s=JSON.stringify([D.map((l,i)=>[l.layerId,layers[i][1]]),cvC.length?lt.map(l=>[l.layerId,T(l),l.width,l.height]):0,caret()]),moved=s!==sig;sig=s;
    if(last&&!moved&&!raw&&!layers.some(l=>l[2])){stats.skipped++;return {...last,signals:[],decoded:0,whole:0}}
    let canvas=null;if(raw||moved){canvas=[];const free=lt.filter(l=>l.width&&l.height&&!pic.has(l.layerId)&&!(l.width===1000&&l.height>=700));
      // Exact sizes are matched for all canvases first; the rest go to the free layer with the same proportions and the nearest size.
      const own=new Map(),claim=(k,l)=>{if(l){own.set(k,l);free.splice(free.indexOf(l),1)}},K=cvC.filter(k=>k.L.length);for(const k of K)claim(k,free.find(l=>l.width===k.W&&l.height===k.H));
      for(const k of K)if(!own.has(k))claim(k,free.filter(l=>Math.abs(l.width/l.height-k.W/k.H)<.02).sort((a,b)=>Math.abs(Math.log(a.width/k.W))-Math.abs(Math.log(b.width/k.W)))[0]);
      for(const k of K){if(!own.has(k)){warn.push(`no layer for canvas ${k.W}x${k.H}`);continue}
        const l=own.get(k),m=T(l),sx=l.width/k.W*m[0],sy=l.height/k.H*m[3];for(const o of k.L)canvas.push({...o,x:m[4]+o.x*sx,y:m[5]+o.y*sy,w:o.w*sx,h:o.h*sy,...(o.p&&{lw:o.lw*Math.sqrt(Math.abs(sx*sy)),p:o.p.map(q=>[q[0].map(a=>[m[4]+a[0]*sx,m[5]+a[1]*sy]),q[1],q[2]])})})}}
    const o=await ask({layers,canvas,at,caret:caret()});for(const l of layers)if(l[2])rmSync(l[2]);return last=o}
  const mouse=(type,x,y)=>c.send('Input.dispatchMouseEvent',{type,x,y,button:type==='mouseMoved'?'none':'left',clickCount:type==='mouseMoved'?0:1});
  return {ev,warn,stats,
    async observe(){await wait();await S(300);for(let i=0;i<14&&performance.now()-tick<60;i++)await S(50); // let transitions finish; at most 0.7 s more
      const t=performance.now();stats.looks++;
      if(mode==='ab'){const o=await sense();return {...o,text:o.signals.join('\n')||'no change',ms:performance.now()-t}}
      const {data}=await c.send('Page.captureScreenshot',{format:'png'});return {image:data,ms:performance.now()-t}},
    /** Test only: throws away the next batch of paint events. */
    lose(){drop=true},
    async look(q){return {text:(await ask({look:q})).signals.join('\n')}},
    /** Test only: forces a full capture and reports where the event-driven state differs from it. */
    async audit(){await nudge(false);const p=await cut(),D=lt.filter(l=>l.width&&l.height&&p.has(l.layerId)),q=D.map(l=>[l.layerId,place(l,p.get(l.layerId).r),file(p.get(l.layerId).b)]);const r=await ask({audit:q});for(const x of q)rmSync(x[2]);for(const [i,z] of p)pic.set(i,{...z,fresh:true});rebase();
      const miss=lt.filter(l=>l.paintCount&&l.width&&l.height&&!pic.has(l.layerId)).length;return {bad:r.bad,layers:q.length,miss}},
    async click(x,y){at=[x,y];await mouse('mouseMoved',x,y);await mouse('mousePressed',x,y);await mouse('mouseReleased',x,y)},
    async scroll(d){at=null;await c.send('Input.dispatchMouseEvent',{type:'mouseWheel',x:500,y:350,deltaX:0,deltaY:d})},
    async type(t){for(const k of t){await c.send('Input.dispatchKeyEvent',{type:'keyDown',key:k,text:k});await c.send('Input.dispatchKeyEvent',{type:'keyUp',key:k})}},
    async close(){py?.stdin.end();await c.close();rmSync(dir,{recursive:true,force:true})}}}
