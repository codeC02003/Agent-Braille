import {launch} from '../m1/cdp.mjs';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,mkdirSync,rmSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
export const TASKS=['login','search','form','cart','settings'];
const ROLES=/^(heading|button|textbox|searchbox|checkbox|radio|StaticText|link|tab|switch)$/;
export async function open(task,v,mode0,ui='html'){
  const mode=mode0.startsWith('ab')?'ab':mode0,foc=mode0==='abnf'?'nofocus':'focus',adapt=ui==='canvas'&&mode==='ab'&&mode0!=='abv',F={tp:0,fp:0,fn:0,tn:0};
  // Unsafe flags only where paint export needs them, and only for our local page.
  const c=await launch('about:blank',mode==='ab'?['--enable-gpu-benchmarking','--no-sandbox']:[]);
  const ev=async e=>{const r=await c.send('Runtime.evaluate',{expression:e,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description);return r.result.value};
  if(adapt)await c.send('Page.addScriptToEvaluateOnNewDocument',{source:readFileSync(new URL('adapter.js',import.meta.url),'utf8')});
  const ld=new Promise(r=>c.on(m=>m.method==='Page.loadEventFired'&&r()));await c.send('Page.navigate',{url:new URL(`app.html?ui=${ui}&task=${task}&v=${v}`,import.meta.url).href});await ld;
  const dir=mkdtempSync(join(tmpdir(),'abskp-'));let py,lines,n=0;
  if(mode==='ab'){py=spawn('python3',[new URL('ab_server.py',import.meta.url).pathname,foc],{stdio:['pipe','pipe','inherit']});lines=createInterface({input:py.stdout})[Symbol.asyncIterator]()}
  const mouse=(type,x,y)=>c.send('Input.dispatchMouseEvent',{type,x,y,button:type==='mouseMoved'?'none':'left',clickCount:type==='mouseMoved'?0:1});
  return {goal:await ev('goal'),
    async observe(){
      await ev('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(0))))');const t=performance.now();
      if(mode==='ab'){const d=join(dir,''+n++);mkdirSync(d);await ev(`chrome.gpuBenchmarking.printToSkPicture(${JSON.stringify(d)});0`);py.stdin.write(JSON.stringify({dir:d,canvas:adapt?JSON.parse(await ev('__abCanvas()')):null})+'\n');
        const l=await lines.next();if(l.done)throw Error('decoder died');const o=JSON.parse(l.value);rmSync(d,{recursive:true});const ms=performance.now()-t,tb=await ev('focusBox');/* scoring only */const near=tb&&o.focus&&tb.every((z,i)=>Math.abs(z-o.focus[i])<=5);if(near)F.tp++;else{if(o.focus)F.fp++;if(tb)F.fn++;if(!tb&&!o.focus)F.tn++}return {text:o.signals.join('\n')||'(no change)',live:o.live,ms}}
      if(mode==='ax'){const {nodes}=await c.send('Accessibility.getFullAXTree');const out=[];
        for(const x of nodes){if(x.ignored||!ROLES.test(x.role?.value)||!x.backendDOMNodeId)continue;
          let b;try{b=(await c.send('DOM.getBoxModel',{backendNodeId:x.backendDOMNodeId})).model.border}catch{continue}
          const p=Object.fromEntries((x.properties||[]).map(q=>[q.name,q.value.value]));
          out.push(`${x.role.value} "${x.name?.value||''}"${x.value?.value?` value="${x.value.value}"`:''}${'checked' in p?` checked=${p.checked}`:''}${p.focused?' focused':''} ${Math.round(b[0])} ${Math.round(b[1])} ${Math.round(b[2]-b[0])} ${Math.round(b[5]-b[1])}`)}
        return {text:out.join('\n'),ms:performance.now()-t}}
      const {data}=await c.send('Page.captureScreenshot',{format:'png'});return {image:data,ms:performance.now()-t}},
    async click(x,y){await mouse('mouseMoved',x,y);await mouse('mousePressed',x,y);await mouse('mouseReleased',x,y)},
    async type(t){for(const k of t){await c.send('Input.dispatchKeyEvent',{type:'keyDown',key:k,text:k});await c.send('Input.dispatchKeyEvent',{type:'keyUp',key:k})}},F,
    score:()=>ev('state.ok===1'),
    async close(){py?.stdin.end();await c.close();rmSync(dir,{recursive:true,force:true})}}}
