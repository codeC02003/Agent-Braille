// Canvas2D adapter: copies drawing commands, one list per canvas, in canvas pixels. No positions, paths, images or WebGL.
(()=>{const P=CanvasRenderingContext2D.prototype,M=P.measureText,A=[],K=new Map();let V=0;
const rec=c=>{let r=K.get(c);if(!r){r={c,L:new Map(),n:0};K.set(c,r);A.push(r)}return r};
const pt=(c,x,y)=>{const m=c.getTransform();return[m.a*x+m.c*y+m.e,m.b*x+m.d*y+m.f,m.a,m.d]};
const wrap=(n,f)=>{const o=P[n];P[n]=function(...a){const r=o.apply(this,a);V++;try{f(rec(this),this,...a)}catch{}return r}};
const norm=(c,x,y,w,h)=>{const p=pt(c,x,y);let W=w*p[2],H=h*p[3],X=p[0],Y=p[1];if(W<0){X+=W;W=-W}if(H<0){Y+=H;H=-H}return[X,Y,W,H]};
const cover=(r,x,y,w,h)=>{const e=.01,k=[x,y,w,h].join();if(r.L.size>4096&&w*h<256){r.L.delete('0,'+k);return}for(const[q,o]of r.L)if(o.x>=x-e&&o.y-(o.t?o.h:0)>=y-e&&o.x+o.w<=x+w+e&&(o.t?o.y:o.y+o.h)<=y+h+e)r.L.delete(q)};
wrap('fillText',(r,c,t,x,y)=>{const p=pt(c,x,y),w=M.call(c,t).width*p[2],al=c.textAlign;r.L.set('t'+r.n++,{t:String(t),x:p[0]-(al==='center'?w/2:al==='right'||al==='end'?w:0),y:p[1],w,h:14,c:String(c.fillStyle)})});
wrap('fillRect',(r,c,x,y,w,h)=>{const b=norm(c,x,y,w,h);cover(r,...b);r.L.set('0,'+b.join(),{x:b[0],y:b[1],w:b[2],h:b[3],c:String(c.fillStyle),s:0})});
wrap('strokeRect',(r,c,x,y,w,h)=>{const b=norm(c,x,y,w,h);r.L.set('1,'+b.join(),{x:b[0],y:b[1],w:b[2],h:b[3],c:String(c.strokeStyle),s:1})});
wrap('clearRect',(r,c,x,y,w,h)=>cover(r,...norm(c,x,y,w,h)));
Object.defineProperty(window,'__abCanvas',{value:v=>v===V?'':JSON.stringify({V,C:A.map(r=>({W:r.c.canvas.width,H:r.c.canvas.height,L:[...r.L.values()]}))})})})();
