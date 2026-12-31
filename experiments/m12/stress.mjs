// Hard cases for the event-driven cache: moving layers, popups, nested scroll, page scroll, animation, canvas, lost updates. No model.
import {open} from './env.mjs';const W=ms=>new Promise(r=>setTimeout(r,ms));let bad=0;const ok=(n,v,x='')=>{if(!v)bad++;console.log(v?'pass':'FAIL',n,v?'':x)};
const e=await open(new URL('../m10/stress.html',import.meta.url).href,'ab');const at=id=>e.ev(`(()=>{const b=${id}.getBoundingClientRect();return[b.x+b.width/2,b.y+b.height/2]})()`),press=async id=>{await e.click(...await at(id));return e.observe()};
const same=async n=>{const a=await e.audit();ok(n+' matches full capture',!a.bad.length&&!a.miss,JSON.stringify(a).slice(0,400))};const pos=(o,t)=>o.live.find(l=>l.text===t);
let o=await e.observe();ok('first look',pos(o,'Mover')&&pos(o,'Count 1')&&!pos(o,'Popup text'),o.text);await same('first');const x0=pos(o,'Mover').x;
o=await press('btna');ok('layer moved without repaint',Math.abs(pos(o,'Mover').x-x0-40)<1,o.text);await same('move');
o=await press('btnb');ok('popup appears',pos(o,'Popup text'),o.text);await same('popup');o=await press('btnb');ok('popup vanishes',!pos(o,'Popup text'),o.text);await same('popup gone');
o=await press('btnd');ok('canvas update',pos(o,'Count 2')&&!pos(o,'Count 1'),o.text);o=await press('btne');ok('colour change',/color 0af/.test(o.text),o.text);await same('colour');
await e.ev('s.scrollTop=90');o=await e.observe();ok('nested scroll',pos(o,'Row 4')&&!pos(o,'Row 1'),o.text);await same('nested scroll');
await e.scroll(100);await W(400);o=await e.observe();const y=await e.ev('m.getBoundingClientRect().y');ok('page scroll, fixed bar stays',pos(o,'Fixed bar')?.y<40&&Math.abs(pos(o,'Mover').y-y-14)<4,`${pos(o,'Mover')?.y} ${y}`);await same('page scroll');
await e.ev('scrollTo(0,0)');await e.observe();const f0=e.stats.full;o=await e.observe();ok('idle: nothing sent, no capture',o.text==='no change'&&e.stats.full===f0,o.text);
await press('btnc');for(let i=0;i<4;i++){o=await e.observe();if(o.why)ok('reader during animation',false,o.why)}ok('animation: still sees page',pos(o,'Mover'));await press('btnc');await e.observe();await same('after animation');
e.lose();const f1=e.stats.full;o=await press('btne');await e.ev("m.textContent='Changed'");o=await e.observe();e.lose();await e.ev("m.textContent='Lost once'");o=await e.observe();ok('lost update is noticed and recaptured',e.stats.full>f1&&pos(o,'Lost once'),`full ${f1}->${e.stats.full} `+o.text);
console.log(JSON.stringify(e.stats),e.warn,bad?bad+' FAILED':'all passed');await e.close();process.exit(bad?1:0)
