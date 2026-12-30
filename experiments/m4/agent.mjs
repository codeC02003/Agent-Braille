// LLM agent. Usage: node agent.mjs out.json model [task:variant:mode ...]   (no list = all 45)
import {open} from './env.mjs';import JOBS from './jobs.mjs';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
const [out,model,...sel]=process.argv.slice(2);
const SENSE={ab:`You cannot see the screen. You receive drawing signals from it. The first message lists everything; later messages list only what changed.
CREATE #id TEXT "words" x y (x = left edge, y = text baseline) | CREATE #id RECT x y w h color (x y = top-left) | MOVE #id dx dy | TEXT #id "new words" | COLOR #id color | REMOVE #id. UNCERTAIN means the id match may be wrong.`,
ax:`You cannot see the screen. Each message lists the accessibility tree of the whole page: role "name" state x y w h (x y = top-left).`,
shot:`Each message is a screenshot of the page, 1000 pixels wide. Coordinates are pixels from the top-left.`};
SENSE.abnf=SENSE.abv=SENSE.ab;SENSE.ab+=' FOCUS #id = that box now receives typing; FOCUS none = no box does.';
const SYS=m=>`You operate a web page to complete a task. ${SENSE[m]}
Reply with exactly one JSON object and nothing else, one action per reply:
{"click":[x,y]} clicks a point | {"type":"text"} types into the focused field | {"done":true} when the task is complete.
You have at most 20 actions.`;
// Uses the claude.ai login: the invalid ANTHROPIC_API_KEY is dropped for this child process only.
const {ANTHROPIC_API_KEY:_,...ENV}=process.env;
function llm(mode,cwd){
  const p=spawn('claude',['-p','--model',model,'--input-format','stream-json','--output-format','stream-json','--verbose','--tools','','--strict-mcp-config','--setting-sources','','--disable-slash-commands','--no-session-persistence','--system-prompt',SYS(mode)],{cwd,env:ENV,stdio:['pipe','pipe','pipe']});
  let err='';p.stderr.on('data',d=>err+=d);const it=createInterface({input:p.stdout})[Symbol.asyncIterator]();
  return {async ask(content){p.stdin.write(JSON.stringify({type:'user',message:{role:'user',content}})+'\n');
      for(;;){const l=await it.next();if(l.done)throw Error('model process ended '+err.slice(0,300));let m;try{m=JSON.parse(l.value)}catch{continue}if(m.type==='result'){if(m.is_error)throw Error('model error '+m.api_error_status+' '+String(m.result).slice(0,300));return m}}},
    end(){p.stdin.end();p.kill()}}}
async function run(task,v,mode,ui){const r={task,v,mode,ui,ok:false,actions:0,badReplies:0,inTok:0,outTok:0,obsMs:0,obsBytes:0,log:[]},t0=performance.now();let e,m,cwd=mkdtempSync(join(tmpdir(),'abllm-'));
  try{e=await open(task,v,mode,ui);m=llm(mode,cwd);let pre=`Task: ${e.goal}`;
    while(true){const o=await e.observe();r.obsMs+=o.ms;if(o.text)r.obsBytes+=o.text.length;
      const c=o.image?[{type:'text',text:pre||'Screen now:'},{type:'image',source:{type:'base64',media_type:'image/png',data:o.image}}]:[{type:'text',text:(pre?pre+'\n\n':'')+o.text}];pre='';
      const a=await m.ask(c),u=a.usage||{};r.inTok+=(u.input_tokens||0)+(u.cache_read_input_tokens||0)+(u.cache_creation_input_tokens||0);r.outTok+=u.output_tokens||0;r.cost=a.total_cost_usd;
      r.log.push(a.result);let j;try{j=JSON.parse(a.result.match(/\{.*?\}/s)[0])}catch{j={}}
      if(j.done){r.end='done';break}if(r.actions>=20){r.end='limit';break}r.actions++;
      if(Array.isArray(j.click)&&j.click.length===2&&j.click.every(Number.isFinite))await e.click(...j.click);else if(typeof j.type==='string')await e.type(j.type);else{r.badReplies++;pre='Invalid reply. Send one JSON action.'}}
    r.F=e.F;r.ok=await e.score()}catch(x){r.error=x.message}finally{m?.end();await e?.close();rmSync(cwd,{recursive:true,force:true})}
  r.sec=(performance.now()-t0)/1e3;return r}
const ui=r=>r.ui+' '+r.task+r.v;
const jobs=sel.length?sel.map(s=>s.split(':')):[...JOBS];const res=[];let spent=0;
await Promise.all([0,1,2,3,4,5,6].map(async()=>{for(let j;j=jobs.shift();){const r=await run(j[0],+j[1],j[2],j[3]);spent+=r.cost||0;if(spent>.5){jobs.length=0;console.log('BUDGET STOP')};res.push(r);writeFileSync(out,JSON.stringify(res,null,1));if(r.error)console.log(r.mode,ui(r),r.error)}}));

console.log('runs',res.length,'cost $'+spent.toFixed(3));
