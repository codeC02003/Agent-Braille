import {launch} from '../m1/cdp.mjs';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,mkdirSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
export const TASKS=['login','search','form','cart','settings'];
const ROLES=/^(heading|button|textbox|searchbox|checkbox|radio|StaticText|link|tab|switch)$/;
export async function open(task,v,mode){
  // Unsafe flags only where paint export needs them, and only for our local page.
  const c=await launch(new URL(`app.html?task=${task}&v=${v}`,import.meta.url).href,mode==='ab'?['--enable-gpu-benchmarking','--no-sandbox']:[]);
  const ev=async e=>{const r=await c.send('Runtime.evaluate',{expression:e,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description);return r.result.value};
  const dir=mkdtempSync(join(tmpdir(),'abskp-'));let py,lines,n=0;
  if(mode==='ab'){py=spawn('python3',[new URL('ab_server.py',import.meta.url).pathname],{stdio:['pipe','pipe','inherit']});lines=createInterface({input:py.stdout})[Symbol.asyncIterator]()}
  const mouse=(type,x,y)=>c.send('Input.dispatchMouseEvent',{type,x,y,button:type==='mouseMoved'?'none':'left',clickCount:type==='mouseMoved'?0:1});
  return {goal:await ev('goal'),
    async observe(){
      await ev('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(0))))');const t=performance.now();
      if(mode==='ab'){const d=join(dir,''+n++);mkdirSync(d);await ev(`chrome.gpuBenchmarking.printToSkPicture(${JSON.stringify(d)});0`);py.stdin.write(d+'\n');
        const l=await lines.next();if(l.done)throw Error('decoder died');const o=JSON.parse(l.value);rmSync(d,{recursive:true});return {text:o.signals.join('\n')||'(no change)',live:o.live,layers:o.layers,flags:o.flags,ms:performance.now()-t}}
      if(mode==='ax'){const {nodes}=await c.send('Accessibility.getFullAXTree');const out=[];
        for(const x of nodes){if(x.ignored||!ROLES.test(x.role?.value)||!x.backendDOMNodeId)continue;
          let b;try{b=(await c.send('DOM.getBoxModel',{backendNodeId:x.backendDOMNodeId})).model.border}catch{continue}
          const p=Object.fromEntries((x.properties||[]).map(q=>[q.name,q.value.value]));
          out.push(`${x.role.value} "${x.name?.value||''}"${x.value?.value?` value="${x.value.value}"`:''}${'checked' in p?` checked=${p.checked}`:''}${p.focused?' focused':''} ${Math.round(b[0])} ${Math.round(b[1])} ${Math.round(b[2]-b[0])} ${Math.round(b[5]-b[1])}`)}
        return {text:out.join('\n'),ms:performance.now()-t}}
      const {data}=await c.send('Page.captureScreenshot',{format:'png'});return {image:data,ms:performance.now()-t}},
    async click(x,y){await mouse('mouseMoved',x,y);await mouse('mousePressed',x,y);await mouse('mouseReleased',x,y)},
    async type(t){await c.send('Input.insertText',{text:t})},
    score:()=>ev('state.ok===1'),
    async close(){py?.stdin.end();await c.close();rmSync(dir,{recursive:true,force:true})}}}
