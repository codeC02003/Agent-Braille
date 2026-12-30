// Post-hoc, no model, frozen files untouched: which way of tracing yields a list for every painted layer?
import {launch} from '../m1/cdp.mjs';
const S=['disabled-by-default-cc.debug.display_items'];const W=ms=>new Promise(r=>setTimeout(r,ms));
await Promise.all(['todo','calc','pixel'].map(async a=>{const c=await launch('about:blank',['--host-resolver-rules=MAP * ~NOTFOUND']);let E=[],fin,lt=[];
 c.on(m=>{if(m.method==='Tracing.dataCollected')E.push(...m.params.value);if(m.method==='Tracing.tracingComplete')fin();if(m.method==='LayerTree.layerTreeDidChange'&&m.params.layers)lt=m.params.layers});
 await c.send('Emulation.setDeviceMetricsOverride',{width:1000,height:700,deviceScaleFactor:1,mobile:false});await c.send('DOM.enable');await c.send('LayerTree.enable');
 const start=()=>{E=[];return c.send('Tracing.start',{transferMode:'ReportEvents',traceConfig:{includedCategories:S}})},stop=async t=>{await W(300);const d=new Promise(r=>fin=r);await c.send('Tracing.end');await d;
  const rp=new Set(E.filter(e=>e.name==='process_name'&&e.args.name==='Renderer').map(e=>e.pid)),L=E.filter(e=>e.name.startsWith('cc::DisplayItemList')&&rp.has(e.pid)&&e.args.snapshot?.skp64).map(e=>e.args.snapshot.params.layer_rect.slice(2).join('x'));
  const need=lt.filter(l=>l.paintCount>0).map(l=>l.width+'x'+l.height),pool=[...L];const miss=need.filter(n=>{const i=pool.indexOf(n);if(i<0)return true;pool.splice(i,1)});if(t[0]==='1')console.log(a,'sent',[...new Set(E.filter(e=>e.name.startsWith('cc::DisplayItemList')&&rp.has(e.pid)&&e.args.snapshot?.skp64).map(e=>e.args.snapshot.params.layer_rect.join()))].join(' | '),'WANT',need.join(' | '));console.log(a,t,'layers',need.length,'missing',miss.length,miss.slice(0,4).join())};
 await start();await c.send('Page.navigate',{url:new URL(`apps/${a}/index.html`,import.meta.url).href});await W(900);await c.send('LayerTree.disable');await c.send('LayerTree.enable');await c.send('Overlay.enable');await c.send('Overlay.highlightRect',{x:0,y:0,width:1,height:1,color:{r:0,g:0,b:0,a:0}});await W(100);await c.send('Overlay.hideHighlight');await stop('1 traced from load');
 await start();await c.send('Emulation.setDefaultBackgroundColorOverride',{color:{r:255,g:255,b:253,a:1}});await stop('2 frozen method (background nudge)');
 await start();await c.send('Emulation.setDeviceMetricsOverride',{width:1000,height:700,deviceScaleFactor:1.01,mobile:false});await c.send('Emulation.setDeviceMetricsOverride',{width:1000,height:700,deviceScaleFactor:1,mobile:false});await stop('3 scale nudge');
 await c.close()}));process.exit()
