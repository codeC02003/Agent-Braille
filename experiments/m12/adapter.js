// Canvas2D adapter: copies drawing commands, one list per canvas, in canvas pixels. No images or WebGL. M12: paths, except Path2D objects.
(()=>{const P=CanvasRenderingContext2D.prototype,M=P.measureText,A=[],K=new Map();let V=0;
const rec=c=>{let r=K.get(c);if(!r){r={c,L:new Map(),n:0};K.set(c,r);A.push(r)}return r};
const pt=(c,x,y)=>{const m=c.getTransform();return[m.a*x+m.c*y+m.e,m.b*x+m.d*y+m.f,m.a,m.d]};
const wrap=(n,f)=>{const o=P[n];P[n]=function(...a){const r=o.apply(this,a);V++;try{f(rec(this),this,...a)}catch{}return r}};
const norm=(c,x,y,w,h)=>{const p=pt(c,x,y);let W=w*p[2],H=h*p[3],X=p[0],Y=p[1];if(W<0){X+=W;W=-W}if(H<0){Y+=H;H=-H}return[X,Y,W,H]};
const cover=(r,x,y,w,h)=>{const e=.01,k=[x,y,w,h].join();if(r.L.size>4096&&w*h<256){r.L.delete('0,'+k);return}for(const[q,o]of r.L)if(o.x>=x-e&&o.y-(o.t?o.h:0)>=y-e&&o.x+o.w<=x+w+e&&(o.t?o.y:o.y+o.h)<=y+h+e)r.L.delete(q)};
wrap('fillText',(r,c,t,x,y)=>{const p=pt(c,x,y),w=M.call(c,t).width*p[2],al=c.textAlign;r.L.set('t'+r.n++,{t:String(t),x:p[0]-(al==='center'?w/2:al==='right'||al==='end'?w:0),y:p[1],w,h:14,c:String(c.fillStyle)})});
wrap('fillRect',(r,c,x,y,w,h)=>{const b=norm(c,x,y,w,h);cover(r,...b);r.L.set('0,'+b.join(),{x:b[0],y:b[1],w:b[2],h:b[3],c:String(c.fillStyle),s:0})});
wrap('strokeRect',(r,c,x,y,w,h)=>{const b=norm(c,x,y,w,h);r.L.set('1,'+b.join(),{x:b[0],y:b[1],w:b[2],h:b[3],c:String(c.strokeStyle),s:1})});
// Paths: remembered while they are built, recorded when stroked or filled.
const Q=new WeakMap(),path=c=>{let q=Q.get(c);if(!q)Q.set(c,q=[]);return q};
const quiet=(n,f)=>{const o=P[n];if(!o)return;P[n]=function(...a){const r=o.apply(this,a);try{f(path(this),this,...a)}catch{}return r}};
const at=(c,x,y)=>pt(c,x,y).slice(0,2),go=(q,c,x,y,v)=>{let s=q[q.length-1];if(!s||s[1]){s=[[s?s[0][0]:at(c,x,y)],0,0];q.push(s)}if(v)s[2]=1;s[0].push(at(c,x,y))};
quiet('beginPath',(q,c)=>Q.set(c,[]));quiet('moveTo',(q,c,x,y)=>q.push([[at(c,x,y)],0,0]));quiet('lineTo',(q,c,x,y)=>go(q,c,x,y));quiet('closePath',q=>{if(q.length)q[q.length-1][1]=1});
quiet('rect',(q,c,x,y,w,h)=>q.push([[at(c,x,y),at(c,x+w,y),at(c,x+w,y+h),at(c,x,y+h)],1,0]));quiet('roundRect',(q,c,x,y,w,h)=>q.push([[at(c,x,y),at(c,x+w,y),at(c,x+w,y+h),at(c,x,y+h)],1,0]));
const arc=(q,c,x,y,a,b,t,s,e,ccw)=>{let d=e-s;const F=Math.PI*2;if(ccw?d<=-F:d>=F)d=ccw?-F:F;else{d%=F;if(ccw&&d>0)d-=F;if(!ccw&&d<0)d+=F}const n=Math.max(4,Math.ceil(Math.abs(d)/F*16));
 for(let i=0;i<=n;i++){const u=s+d*i/n,X=a*Math.cos(u),Y=b*Math.sin(u),x1=x+X*Math.cos(t)-Y*Math.sin(t),y1=y+X*Math.sin(t)+Y*Math.cos(t);if(!i&&(!q.length||q[q.length-1][1]))q.push([[at(c,x1,y1)],0,1]);else go(q,c,x1,y1,1)}if(Math.abs(d)>=F-.01&&q[q.length-1][0].length<=n+2)q[q.length-1][1]=1};
quiet('arc',(q,c,x,y,r,s,e,w)=>arc(q,c,x,y,r,r,0,s,e,w));quiet('ellipse',(q,c,x,y,a,b,t,s,e,w)=>arc(q,c,x,y,a,b,t,s,e,w));
const bez=(q,c,p)=>{const s=q[q.length-1];if(!s)return;const m=c.getTransform().inverse(),z=s[0][s[0].length-1],o=[m.a*z[0]+m.c*z[1]+m.e,m.b*z[0]+m.d*z[1]+m.f],k=[o,...p];for(const u of[.25,.5,.75,1]){let v=k;while(v.length>1)v=v.slice(1).map((b,i)=>[v[i][0]*(1-u)+b[0]*u,v[i][1]*(1-u)+b[1]*u]);go(q,c,...v[0],1)}};
quiet('quadraticCurveTo',(q,c,a,b,x,y)=>bez(q,c,[[a,b],[x,y]]));quiet('bezierCurveTo',(q,c,a,b,d,e,x,y)=>bez(q,c,[[a,b],[d,e],[x,y]]));
const ink=(r,c,s)=>{const q=path(c).filter(s=>s[0].length>1);if(!q.length||r.L.size>4096)return;const f=v=>v.length>48?v.filter((_,i)=>i%Math.ceil(v.length/40)===0||i===v.length-1):v,p=q.slice(0,400).map(s=>[f(s[0]).map(a=>[+a[0].toFixed(1),+a[1].toFixed(1)]),!!s[1],!!s[2]||s[0].length>48]);
 let x=1e9,y=1e9,X=-1e9,Y=-1e9;for(const s of p)for(const a of s[0]){x=Math.min(x,a[0]);y=Math.min(y,a[1]);X=Math.max(X,a[0]);Y=Math.max(Y,a[1])}
 const t=c.getTransform(),k='p'+s+[x,y,X,Y,p.length,p[0][0].length,p[0][0][0]];r.L.delete(k);r.L.set(k,{p,x,y,w:X-x,h:Y-y,c:String(s?c.strokeStyle:c.fillStyle),s,lw:c.lineWidth*Math.sqrt(Math.abs(t.a*t.d-t.b*t.c))})};
wrap('stroke',(r,c,a)=>{if(!a)ink(r,c,1)});wrap('fill',(r,c,a)=>{if(!a||typeof a==='string')ink(r,c,0)});
wrap('clearRect',(r,c,x,y,w,h)=>cover(r,...norm(c,x,y,w,h)));
Object.defineProperty(window,'__abCanvas',{value:v=>v===V?'':JSON.stringify({V,C:A.map(r=>({W:r.c.canvas.width,H:r.c.canvas.height,L:[...r.L.values()]}))})})})();
