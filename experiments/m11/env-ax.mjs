// Accessibility tree arm of M11: m8/env.mjs with more roles let through (grid cells, number fields, menus, sliders, images).
// Sandbox ON, no network, throwaway profile. Modes: ab | ax | shot
import {launch} from '../m1/cdp.mjs';import {spawn} from 'node:child_process';import {createInterface} from 'node:readline';
import {mkdtempSync,rmSync,readFileSync,writeFileSync} from 'node:fs';import {tmpdir} from 'node:os';import {join} from 'node:path';
const ROLES=/^(heading|button|textbox|searchbox|checkbox|radio|StaticText|link|tab|switch|spinbutton|combobox|slider|gridcell|cell|menuitem|option|image)$/;
export async function open(url,mode,setup=''){
  const c=await launch('about:blank',['--host-resolver-rules=MAP * ~NOTFOUND']);await c.send('Network.enable');await c.send('Network.setBlockedURLs',{urls:['http://*','https://*','ws://*','wss://*']});
  await c.send('Emulation.setDeviceMetricsOverride',{width:1000,height:700,deviceScaleFactor:1,mobile:false});
  const ev=async e=>{const r=await c.send('Runtime.evaluate',{expression:e,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description);return r.result.value};
  const wait=()=>ev('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(0))))');
  let lt=[],E=null,fin=null;c.on(m=>{if(m.method==='LayerTree.layerTreeDidChange'&&m.params.layers)lt=m.params.layers;if(m.method==='Tracing.dataCollected')E?.push(...m.params.value);if(m.method==='Tracing.tracingComplete')fin?.();if(m.method==='Page.javascriptDialogOpening')c.send('Page.handleJavaScriptDialog',{accept:true})});
  if(setup)await c.send('Page.addScriptToEvaluateOnNewDocument',{source:setup});
  if(mode==='ab')await c.send('Page.addScriptToEvaluateOnNewDocument',{source:readFileSync(new URL('../m8/adapter.js',import.meta.url),'utf8')});
  const ld=new Promise(r=>c.on(m=>m.method==='Page.loadEventFired'&&r()));await c.send('Page.navigate',{url});await ld;
  const dir=mkdtempSync(join(tmpdir(),'ab5-'));let py,lines,n=0,retries=0;
  if(mode==='ab'){await c.send('DOM.enable');await c.send('LayerTree.enable');py=spawn('python3',[new URL('../m8/server.py',import.meta.url).pathname],{stdio:['pipe','pipe','inherit']});lines=createInterface({input:py.stdout})[Symbol.asyncIterator]()}
  const warn=[];
  // Toggling auto-dark makes Chrome re-send every layer in paint order, so each look is complete and nothing is cached.
  const lists=async()=>{for(let k=0;k<4;k++){const r=await grab(k);if(r)return r}throw Error('layers never settled')};
  const grab=async k=>{E=[];lt=[];await c.send('LayerTree.disable');await c.send('LayerTree.enable');
    const done=new Promise(r=>fin=r);await c.send('Tracing.start',{transferMode:'ReportEvents',traceConfig:{includedCategories:['disabled-by-default-cc.debug.display_items']}});
    await c.send('Emulation.setAutoDarkModeOverride',{enabled:true});await wait();await c.send('Emulation.setAutoDarkModeOverride',{enabled:false});await wait();
    if(k||!lt.length){await c.send('Overlay.enable');await c.send('Overlay.highlightRect',{x:0,y:0,width:1,height:1,color:{r:0,g:0,b:0,a:0}});await wait();await c.send('Overlay.hideHighlight');await wait()} // canvas-only pages need a push
    await c.send('Tracing.end');await done;for(let i=0;i<10&&!lt.length;i++)await new Promise(r=>setTimeout(r,50));if(!lt.length)return null;
    const rp=new Set(E.filter(e=>e.name==='process_name'&&e.args.name==='Renderer').map(e=>e.pid));
    const L=E.filter(e=>e.name.startsWith('cc::DisplayItemList')&&rp.has(e.pid)&&e.args.snapshot?.skp64).map(e=>({b:e.args.snapshot.skp64,r:e.args.snapshot.params.layer_rect,ts:e.ts})).sort((a,b)=>a.ts-b.ts);
    const T=l=>{const t=l.transform||[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],x=l.offsetX,y=l.offsetY;return[t[0],t[1],t[4],t[5],t[0]*x+t[4]*y+t[12],t[1]*x+t[5]*y+t[13]]};
    const Y=lt.filter(l=>l.width&&l.height),out=[],want=Y.filter(l=>l.paintCount>0),N=want.length,last=L.slice(L.length-N),prev=L.slice(L.length-2*N,L.length-N);
    // Order match, accepted only if the last two full rounds agree and shapes are plausible; otherwise look again.
    const sure=(p,l)=>{const near=(a,b)=>Math.min(a,b)/Math.max(a,b)>=.9||Math.abs(a-b)<=2;return near(p.r[2],l.width)||near(p.r[3],l.height)};
    if(N&&(L.length<2*N||last.some((p,i)=>p.r.join()!==prev[i].r.join()||!sure(p,want[i])))){retries++;if(k<3)return null;warn.push(`unsure layer match: ${L.length} pictures, ${N} layers`);if(L.length<N)return null}
    want.forEach((l,i)=>{const f=join(dir,n+++'.skp');writeFileSync(f,Buffer.from(last[i].b,'base64'));const m=T(l),[ox,oy]=last[i].r;out.push({path:f,m:[m[0],m[1],m[2],m[3],m[0]*ox+m[2]*oy+m[4],m[1]*ox+m[3]*oy+m[5]]})});
    const cv=[],free=Y.filter(l=>!l.paintCount&&!(l.width===1000&&l.height>=700));
    for(const k of JSON.parse(await ev('__abCanvas()'))){if(!k.L.length)continue;let i=free.findIndex(l=>l.width===k.W&&l.height===k.H);if(i<0)i=free.findIndex(l=>Math.abs(l.width/l.height-k.W/k.H)<.02);if(i<0){warn.push(`no layer for canvas ${k.W}x${k.H}`);continue}
      const l=free.splice(i,1)[0],m=T(l),sx=l.width/k.W*m[0],sy=l.height/k.H*m[3];for(const o of k.L)cv.push({...o,x:m[4]+o.x*sx,y:m[5]+o.y*sy,w:o.w*sx,h:o.h*sy})}
    return {lists:out,canvas:cv}};
  const mouse=(type,x,y)=>c.send('Input.dispatchMouseEvent',{type,x,y,button:type==='mouseMoved'?'none':'left',clickCount:type==='mouseMoved'?0:1});
  return {ev,warn,layers:()=>lt,
    async observe(){await wait();await new Promise(r=>setTimeout(r,300));const t=performance.now(); // 300 ms lets transitions finish, same for every mode
      if(mode==='ab'){const q=await lists();py.stdin.write(JSON.stringify(q)+'\n');const l=await lines.next();if(l.done)throw Error('decoder died');const o=JSON.parse(l.value);for(const f of q.lists)rmSync(f.path);return {text:o.signals.join('\n')||'no change',live:o.live,flags:o.flags,lossless:o.lossless,why:o.why,grids:o.grids,retries,focus:o.focus,ms:performance.now()-t}}
      if(mode==='ax'){const {nodes}=await c.send('Accessibility.getFullAXTree');const out=[];
        for(const x of nodes){if(x.ignored||!ROLES.test(x.role?.value)||!x.backendDOMNodeId)continue;let b;try{b=(await c.send('DOM.getBoxModel',{backendNodeId:x.backendDOMNodeId})).model.border}catch{continue}
          const p=Object.fromEntries((x.properties||[]).map(q=>[q.name,q.value.value]));
          out.push(`${x.role.value} "${x.name?.value||''}"${x.value?.value?` value="${x.value.value}"`:''}${'checked' in p?` checked=${p.checked}`:''}${p.focused?' focused':''} ${Math.round(b[0])} ${Math.round(b[1])} ${Math.round(b[2]-b[0])} ${Math.round(b[5]-b[1])}`)}
        return {text:out.join('\n'),ms:performance.now()-t}}
      const {data}=await c.send('Page.captureScreenshot',{format:'png'});return {image:data,ms:performance.now()-t}},
    async click(x,y){await mouse('mouseMoved',x,y);await mouse('mousePressed',x,y);await mouse('mouseReleased',x,y)},
    async scroll(d){await c.send('Input.dispatchMouseEvent',{type:'mouseWheel',x:500,y:350,deltaX:0,deltaY:d})},
    async type(t){for(const k of t){await c.send('Input.dispatchKeyEvent',{type:'keyDown',key:k,text:k});await c.send('Input.dispatchKeyEvent',{type:'keyUp',key:k})}},
    async close(){py?.stdin.end();await c.close();rmSync(dir,{recursive:true,force:true})}}}
