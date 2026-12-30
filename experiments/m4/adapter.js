// Canvas2D adapter: copies drawing commands only. Limits: canvas at page origin; no paths, images, clipping or WebGL.
(()=>{const P=CanvasRenderingContext2D.prototype,L=[];const pt=(c,x,y)=>{const m=c.getTransform();return[m.a*x+m.c*y+m.e,m.b*x+m.d*y+m.f,m.a,m.d]};
const wrap=(n,f)=>{const o=P[n];P[n]=function(...a){const r=o.apply(this,a);f(this,...a);return r}};
const cover=(x,y,w,h)=>{for(let i=L.length-1;i>=0;i--){const o=L[i];if(o.x>=x&&o.y-(o.t?o.h:0)>=y&&o.x+o.w<=x+w&&(o.t?o.y:o.y+o.h)<=y+h)L.splice(i,1)}};
const M=P.measureText;wrap('fillText',(c,t,x,y)=>{const p=pt(c,x,y);L.push({t:String(t),x:p[0],y:p[1],w:M.call(c,t).width*p[2],h:14,c:String(c.fillStyle)})});
wrap('fillRect',(c,x,y,w,h)=>{const p=pt(c,x,y);cover(p[0],p[1],w*p[2],h*p[3]);L.push({x:p[0],y:p[1],w:w*p[2],h:h*p[3],c:String(c.fillStyle),s:0})});
wrap('strokeRect',(c,x,y,w,h)=>{const p=pt(c,x,y);L.push({x:p[0],y:p[1],w:w*p[2],h:h*p[3],c:String(c.strokeStyle),s:1})});
wrap('clearRect',(c,x,y,w,h)=>{const p=pt(c,x,y);cover(p[0],p[1],w*p[2],h*p[3])});
Object.defineProperty(window,'__abCanvas',{value:()=>JSON.stringify(L)})})();
