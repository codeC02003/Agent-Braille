// Minimal CDP client: launches an isolated headless Chrome.
import {spawn} from 'node:child_process';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
export async function launch(url,extra=[]){
  const dir=mkdtempSync(join(tmpdir(),'ab-'));
  const p=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    ['--headless=new','--remote-debugging-port=0','--no-first-run','--window-size=1000,700','--user-data-dir='+dir,...extra,'about:blank'],{stdio:['ignore','ignore','pipe']});
  const base=await new Promise((ok,no)=>{let s='';p.stderr.on('data',d=>{s+=d;const m=s.match(/ws:\/\/([^/]+)\//);if(m)ok('http://'+m[1])});p.on('exit',()=>no(Error('chrome exited: '+s)));setTimeout(()=>no(Error('timeout: '+s)),20000).unref()});
  const t=(await (await fetch(base+'/json')).json()).find(t=>t.type==='page');
  const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise((ok,no)=>{ws.onopen=ok;ws.onerror=no});
  let n=0;const wait=new Map(),subs=[];
  ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const w=wait.get(m.id);wait.delete(m.id);m.error?w[1](Error(m.error.message)):w[0](m.result)}else subs.forEach(f=>f(m))};
  const send=(method,params={})=>new Promise((ok,no)=>{wait.set(++n,[ok,no]);ws.send(JSON.stringify({id:n,method,params}))});
  const close=async()=>{ws.close();p.removeAllListeners('exit');const done=new Promise(r=>p.once('exit',r));p.kill();await done;rmSync(dir,{recursive:true,force:true,maxRetries:5,retryDelay:200})};
  await send('Page.enable');
  const loaded=new Promise(r=>subs.push(m=>m.method==='Page.loadEventFired'&&r()));
  await send('Page.navigate',{url});await loaded;
  return {send,on:f=>subs.push(f),close};
}
