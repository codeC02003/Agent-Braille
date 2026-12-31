// LLM agent. Usage: node agent.mjs out.json model [task:mode ...]   (no list = all, both modes)
import {open} from './env.mjs';import {TASKS} from './tasks.mjs';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {mkdtempSync,rmSync,writeFileSync,readFileSync,readdirSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
const [out,model,...sel]=process.argv.slice(2);
const SENSE={ab:`You cannot see the screen. You receive signals about the parts that matter for the task: first an overview, then only changes. Every x,y is the centre of an item: click there. Numbers at the start are ids; colours are hex.
5 [OK] 50,35 = control 5 labelled OK | 6 "Hi" 30,20 = text | 7 [] 60,300 120x30 fff = unlabelled box with size and colour (empty field, icon, work area) | [] 26x26: 8@70,90 f00 9@99,90 0f0 = several such boxes | 6="Yo" new words | move 5-7 +0,-9 | gone 5-7 | 5 color f00 | 5 struck/underlined/plain | focus 5 = item 5 receives typing; focus at 50,35 = the text cursor is there.
also: A | B = further labels on screen, positions not given.
grid 1 = coloured cells: centre of row r, column c is first + (c-1,r-1) x step; (AB)*3 means ABABAB. cell 1 r2 c3 f00 = that cell changed.`,
shot:`Each message is a screenshot of the page, 1000 pixels wide. Coordinates are pixels from the top-left.`};

const SYS=m=>`You operate a web page to complete a task. ${SENSE[m]}
Reply with exactly one JSON object and nothing else, one action per reply:
${m==='ab'?'Only if something you need is not listed, use a look action. Its value is either a label copied from the "also:" line, or a point [x,y] to list what is within 100 pixels of it. | ':''}{"click":[x,y]} clicks a point | {"type":"text"} types into the focused field | {"scroll":pixels} scrolls down (negative = up) | {"done":true} when the task is complete.
You have at most 20 actions.`;
// Uses the claude.ai login: the invalid ANTHROPIC_API_KEY is dropped for this child process only.
const {ANTHROPIC_API_KEY:_,...ENV}=process.env;
function llm(mode,cwd){
  const p=spawn('claude',['-p','--model',model,'--input-format','stream-json','--output-format','stream-json','--verbose','--tools','','--strict-mcp-config','--setting-sources','','--disable-slash-commands','--no-session-persistence','--system-prompt',SYS(mode)],{cwd,env:ENV,stdio:['pipe','pipe','pipe']});
  let err='';p.stderr.on('data',d=>err+=d);const it=createInterface({input:p.stdout})[Symbol.asyncIterator]();
  return {async ask(content){p.stdin.write(JSON.stringify({type:'user',message:{role:'user',content}})+'\n');
      for(;;){const l=await it.next();if(l.done)throw Error('model process ended '+err.slice(0,300));let m;try{m=JSON.parse(l.value)}catch{continue}if(m.type==='result'){if(m.is_error)throw Error('model error '+m.api_error_status+' '+String(m.result).slice(0,300));return m}}},
    end(){p.stdin.end();p.kill()}}}
async function run(task,mode){const K=TASKS[task],r={task,mode,ok:false,actions:0,badReplies:0,inTok:0,outTok:0,obsMs:0,obsBytes:0,log:[]},t0=performance.now();let e,m,cwd=mkdtempSync(join(tmpdir(),'abllm-'));
  try{e=await open(K.url,mode,K.setup,{goal:K.goal});m=llm(mode,cwd);let pre=`Task: ${K.goal}`;
    let asked=null;while(true){const o=asked||await e.observe();asked=null;r.obsMs+=o.ms||0;if(o.text)r.obsBytes+=o.text.length;for(const f of o.flags||[])(r.flags??={})[f]=1;(r.obs??=[]).push(o.text?.slice(0,6000)??'(image)');
      const c=o.image?[{type:'text',text:pre||'Screen now:'},{type:'image',source:{type:'base64',media_type:'image/png',data:o.image}}]:[{type:'text',text:(pre?pre+'\n\n':'')+o.text}];pre='';
      const a=await m.ask(c),u=a.usage||{};r.inTok+=(u.input_tokens||0)+(u.cache_read_input_tokens||0)+(u.cache_creation_input_tokens||0);r.outTok+=u.output_tokens||0;r.cost=a.total_cost_usd;
      r.log.push(a.result);let j;try{j=JSON.parse(a.result.match(/\{.*?\}/s)[0])}catch{j={}}
      if(j.done){r.end='done';break}if(r.actions>=20){r.end='limit';break}r.actions++;
      if(mode==='ab'&&(typeof j.look==='string'||(Array.isArray(j.look)&&j.look.length===2&&j.look.every(Number.isFinite)))){asked=await e.look(j.look);r.asks=(r.asks||0)+1}else if(Array.isArray(j.click)&&j.click.length===2&&j.click.every(Number.isFinite))await e.click(...j.click);else if(typeof j.type==='string')await e.type(j.type);else if(Number.isFinite(j.scroll))await e.scroll(j.scroll);else{r.badReplies++;pre='Invalid reply. Send one JSON action.'}}
    r.warn=[...new Set(e.warn)];r.stats=e.stats;r.ok=!!(await e.ev(K.score))}catch(x){r.error=x.message}finally{m?.end();await e?.close();rmSync(cwd,{recursive:true,force:true})}
  r.sec=(performance.now()-t0)/1e3;return r}
const jobs=sel.length?sel.map(s=>s.split(':')):Object.keys(TASKS).flatMap(t=>['ab','shot'].map(m=>[t,m]));const res=[];
// Hard project cap from the user: $0.50 for all recorded runs together.
let before=0;for(const m of readdirSync(new URL('..',import.meta.url)).filter(d=>/^m\d+$/.test(d)))for(const f of readdirSync(new URL('../'+m,import.meta.url)).filter(f=>f.endsWith('.json'))){try{const R=JSON.parse(readFileSync(new URL('../'+m+'/'+f,import.meta.url)));if(Array.isArray(R))for(const r of R)before+=r.cost||0}catch{}}
const CAP=Math.min(.05,.5-before-.02);console.log('spent before $'+before.toFixed(3)+', stop after $'+CAP.toFixed(3));if(CAP<=0)process.exit(1);if(existsSync(out))throw Error(out+' exists, not overwriting');let spent=0;
await Promise.all([0,1,2,3,4,5].map(async()=>{for(let j;j=jobs.shift();){const r=await run(...j);spent+=r.cost||0;if(spent>CAP){jobs.length=0;console.log('BUDGET STOP')}res.push(r);writeFileSync(out,JSON.stringify(res,null,1));console.log(r.task,r.mode,r.ok?'OK':'FAIL',r.actions,'act',r.inTok,'in',r.end||r.error)}}));
console.log('runs',res.length,'solved',res.filter(r=>r.ok).length,'cost $'+spent.toFixed(3));process.exit()
