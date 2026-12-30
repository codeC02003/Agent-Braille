// Written after the M8 version was frozen, before any model run. Scores read app state (scoring only).
const u=p=>new URL('apps/'+p,import.meta.url).href;
// Same in every mode: a typed "\n" acts as the Enter key (the harness has no key action).
const enter=`addEventListener('keydown',e=>{if(e.key==='\\n'){e.stopImmediatePropagation();e.preventDefault();e.target.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',bubbles:true,cancelable:true}))}},true);`;
const P=`JSON.parse(localStorage.getItem('projects:v1')||'{"projects":[]}').projects`,wait=`await new Promise(r=>setTimeout(r,600));`;
const nm=`(p=>p.name||p.title||p.text)`;
// Chess: the window normally needs a double-click, which the harness lacks, so it is opened beforehand. Piece positions are logged for scoring.
const chess=`addEventListener('load',()=>setTimeout(()=>openWin('win-chess'),300));(()=>{const o=CanvasRenderingContext2D.prototype.fillText,f=CanvasRenderingContext2D.prototype.fillRect;window.__b={};CanvasRenderingContext2D.prototype.fillRect=function(x,y,w,h){if(this.canvas.id==='chess-board'&&x===0&&y===0)window.__b={};return f.apply(this,arguments)};CanvasRenderingContext2D.prototype.fillText=function(t,x,y){if(this.canvas.id==='chess-board'&&/[♔-♟]/.test(t)){const W=this.canvas.width/8;window.__b['abcdefgh'[Math.floor(x/W)]+(8-Math.floor(y/W))]=t}return o.apply(this,arguments)}})();`;
const tf=`addEventListener('load',()=>{const o=window.applyTextTransform;window.__tf=[];window.applyTextTransform=(a,t)=>{window.__tf.push(a);return o(a,t)}});`;
const hint=' (To press Enter, end the typed text with \\n.)';
export const TASKS={
 proj_one:{url:u('task/index.html'),setup:enter,goal:'Create a project called "Alpha".'+hint,score:`(async()=>{${wait}const p=${P};return p.length===1&&${nm}(p[0])==='Alpha'})()`},
 proj_task:{url:u('task/index.html'),setup:enter,goal:'Create a project called "Beta", then add one task called "Research" to it.'+hint,score:`(async()=>{${wait}const p=${P};return p.length===1&&${nm}(p[0])==='Beta'&&p[0].tasks.length===1&&${nm}(p[0].tasks[0])==='Research'})()`},
 text_upper:{url:u('text/index.html'),setup:tf,goal:'Use the app\'s own menu to convert the two demo texts (both panes) to uppercase.',score:`[textareaLeft,textareaRight].every(t=>t.value.length>50&&t.value===t.value.toUpperCase())&&__tf.at(-1)==='upper'`},
 text_lower:{url:u('text/index.html'),setup:tf,goal:'Use the app\'s own menu to convert the two demo texts (both panes) to lowercase.',score:`[textareaLeft,textareaRight].every(t=>t.value.length>50&&t.value===t.value.toLowerCase())&&__tf.at(-1)==='lower'`},
 chess_e4:{url:u('cde/index.html'),setup:chess,goal:'In the chess window you play White, at the bottom. Move the pawn from e2 to e4: click the piece, then its target square.',score:`__b.e4==='♙'&&!__b.e2`},
 chess_nf3:{url:u('cde/index.html'),setup:chess,goal:'In the chess window you play White, at the bottom. Move the knight from g1 to f3: click the piece, then its target square.',score:`__b.f3==='♘'&&!__b.g1`}};
