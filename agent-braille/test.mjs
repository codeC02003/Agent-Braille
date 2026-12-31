// Smoke test on a small built-in page: sees it, acts on it, senses only the change.
import {attach,LEGEND} from './index.mjs';import assert from 'node:assert/strict';import {writeFileSync,rmSync} from 'node:fs';import {tmpdir} from 'node:os';import {join} from 'node:path';import {pathToFileURL} from 'node:url';
const f=join(tmpdir(),`ab-test-${process.pid}.html`);
writeFileSync(f,`<!doctype html><body style="font:16px Helvetica"><p>Hello</p><input style="position:absolute;left:50px;top:100px"><button style="position:absolute;left:50px;top:150px;width:100px;height:30px" onclick="this.textContent='Done'">Go</button><canvas id=k width=200 height=100 style="position:absolute;left:300px;top:100px"></canvas><script>const x=k.getContext('2d');x.fillText('On canvas',10,20)</script>`);
const p=await attach(pathToFileURL(f).href);
try{const a=await p.look();assert(a.sure,a.warnings.join());for(const t of['"Hello"','"Go"','"On canvas" 310,120'])assert(a.signals.includes(t),t+' missing in:\n'+a.signals);
  await p.click(100,165);const b=await p.look();assert.match(b.signals,/"Done"/);assert(!b.signals.includes('Hello'),'resent unchanged text');
  await p.click(80,110);await p.type('abc');assert.match((await p.look()).signals,/"abc"/);assert(LEGEND.length>100);assert.equal((await p.look()).signals,'no change');assert.equal(p.stats.full,1,'more than one full capture')}
finally{await p.close()}
const g=await attach(pathToFileURL(f).href,{goal:'Press the Go button'});
try{const a=await g.look();assert.match(a.signals,/\[Go\] 100,165/);assert(a.sure);await g.click(100,165);assert.match((await g.look()).signals,/="Done"/);assert.match(await g.find('hello'),/"Hello"/);console.log('ok: sees, acts, senses changes, attends to the goal')}
finally{await g.close();rmSync(f)}process.exit()
