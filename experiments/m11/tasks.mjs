// Written after the M11 code was frozen, before any model run. Scores read app state (scoring only).
const u=p=>new URL('apps/'+p+'/index.html',import.meta.url).href;
// Same in every mode: a typed "\n" acts as the Enter key (the harness has no key action).
const enter=`addEventListener('keydown',e=>{if(e.key==='\\n'){e.stopImmediatePropagation();e.preventDefault();e.target.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',bubbles:true,cancelable:true}))}},true);`;
const hint=' (To press Enter, end the typed text with \\n.)';
// A function counts once it is entered and the field has been left, which is when the app draws it.
const fn=f=>`(()=>{const n=s=>s.toLowerCase().replace(/\\s|^y=/g,'').replace(/^y=/,'');return [...document.querySelectorAll('.gc-fn-input')].some(i=>n(i.value)==='${f}'&&document.activeElement!==i&&!i.closest('.gc-fn-error'))&&document.querySelectorAll('.gc-fn-input').length===3})()`;
const emp=(n,s)=>`state.employees.some(e=>String(e.name).trim()==='${n}'&&+e.salary===${s})`;
const deep=`const D=(r=document)=>[...r.querySelectorAll('*')].flatMap(e=>e.shadowRoot?[e,...D(e.shadowRoot)]:[e]);`;
export const TASKS={
 graph_sq:{url:u('graph'),setup:enter,goal:'Add a new function x^2+2 to the graph, keeping the two existing ones. Press Enter after typing so that it is drawn.'+hint,score:fn('x^2+2')},
 graph_sin:{url:u('graph'),setup:enter,goal:'Add a new function sin(x) to the graph, keeping the two existing ones. Press Enter after typing so that it is drawn.'+hint,score:fn('sin(x)')},
 salary_alex:{url:u('salary'),goal:'Enter an employee named "Alex" with a monthly salary of 3000.',score:emp('Alex',3000)},
 salary_sam:{url:u('salary'),goal:'Enter an employee named "Sam" with a monthly salary of 4500.',score:emp('Sam',4500)},
 game_ttt:{url:u('games'),goal:'Open the game Tic-Tac-Toe and place your X in the centre square.',score:`(()=>{${deep}const q=D().filter(e=>e.classList.contains('sq'));return q.length===9&&q[4].textContent.trim()==='X'})()`},
 game_mine:{url:u('games'),goal:'Open the game Minesweeper and reveal at least one cell of the minefield.',score:`(()=>{${deep}return D().some(e=>e.classList.contains('open')&&e.parentElement?.id==='grid')})()`}};
