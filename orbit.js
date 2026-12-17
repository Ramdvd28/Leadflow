// Project fractal noise onto a sphere. Cache the surface, animate light, dust and satellites.
(()=>{
const canvas=$('space'),ctx=canvas.getContext('2d'),surface=document.createElement('canvas');
let seed=23;
const rand=()=>((seed=seed*16807%2147483647)/2147483647);
let grid=Float32Array.from({length:65536},rand);
function noise(x,y){
 let i=Math.floor(x),j=Math.floor(y),a=x-i,b=y-j;
 a=a*a*(3-2*a);b=b*b*(3-2*b);
 let n=(i,j)=>grid[(i&255)+((j&255)<<8)];
 return (1-b)*(n(i,j)*(1-a)+n(i+1,j)*a)+b*(n(i,j+1)*(1-a)+n(i+1,j+1)*a)
}
const stars=Array.from({length:310},()=>[rand(),rand(),rand(),rand()*7]);
let W,H,R,X,Y,sx=0,sy=0,px=0,py=0;
function size(){
 let w=canvas.clientWidth,h=canvas.clientHeight;
 W=canvas.width=surface.width=Math.floor(w*1.35);H=canvas.height=surface.height=Math.floor(h*1.35);
 R=Math.min(W*.39,H*2.12);X=W*.735;Y=R+H*.23;
 let g=surface.getContext('2d'),im=g.createImageData(W,H);
 for(let y=0;y<H;y++)for(let x=Math.max(0,Math.floor(X-R));x<W;x++){
 let u=(x-X)/R,v=(y-Y)/R,d=u*u+v*v;if(d>1)continue;
 let z=Math.sqrt(1-d),a=24*Math.atan2(u,z),b=26*Math.asin(v);
 let f=0,k=1;
 for(let j=0;j<6;j++){f+=k*(noise(a,b)-.5);a=a*2.05+4;b=b*2.08+f*.55;k*=.55}
 let cloud=Math.max(0,f+.07),light=Math.max(.08,1-z*1.38+u*.22);
 let edge=Math.exp(-z*9),haze=Math.exp(-z*3.9),hot=Math.exp(-((u-.17)**2)*13);
 let i=(y*W+x)*4,t=light*(25+cloud*129)+rand()*4;
 im.data[i]=9+t*.86+edge*225+haze*hot*130;
 im.data[i+1]=7+t*.57+edge*209+haze*hot*99;
 im.data[i+2]=22+t*1.84+175*haze+edge*231;im.data[i+3]=255;
 }
 g.putImageData(im,0,0);
}
function glow(x,y,r,c){let g=ctx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,c);g.addColorStop(1,'transparent');ctx.fillStyle=g;ctx.fillRect(x-r,y-r,2*r,2*r)}
function draw(t){
 t=t*.001;px+=(sx-px)*.05;py+=(sy-py)*.05;
 ctx.clearRect(0,0,W,H);
 for(let [a,b,c,p] of stars){
 ctx.fillStyle='rgba(238,225,255,'+(.46+.36*Math.sin(t*c*2+p))+')';
 ctx.fillRect((a*W+t*2*c)%W,b*H,c*1.9+.3,c*1.9+.3)}
 ctx.save();ctx.translate(px,py+Math.sin(t*.5)*4);
 ctx.shadowColor='#b685ff';ctx.shadowBlur=36;ctx.drawImage(surface,0,0);
 ctx.shadowBlur=0;ctx.globalCompositeOperation='lighter';
 let sun=X+R*(.17+Math.sin(.24*t)*.095),top=Y-Math.sqrt(R*R-(sun-X)**2);
 glow(sun,top,105,'#7b48c1');glow(sun,top,29,'#fff7fc');
 ctx.save();ctx.translate(sun,top);ctx.scale(1,.018);glow(0,0,260,'#c4a6ff');ctx.restore();
 for(let j=0;j<3;j++){
 let rx=R*(1.18+j*.16),ry=H*(.43+j*.13),tilt=-.22+j*.035;
 ctx.save();ctx.translate(X,Y-R+H*.19);ctx.rotate(tilt);
 ctx.beginPath();ctx.ellipse(0,0,rx,ry,0,.04,3.11);
 ctx.strokeStyle=['#bf96ff88','#e5caff44','#a679ff30'][j];ctx.lineWidth=j?1:1.8;ctx.stroke();
 let a=(t*(.16+j*.045)+.85+j*1.2)%Math.PI;
 let x=rx*Math.cos(a),y=ry*Math.sin(a);glow(x,y,24,'#b569ff');
 ctx.beginPath();ctx.arc(x,y,3.5,0,7);ctx.fillStyle='white';ctx.fill();ctx.restore()}
 ctx.restore();
 if(!reduced)requestAnimationFrame(draw)
}
canvas.parentElement.addEventListener('pointermove',e=>{sx=(e.offsetX/canvas.clientWidth-.5)*12;sy=(e.offsetY/canvas.clientHeight-.5)*8});
size();draw(0);let timer;addEventListener('resize',()=>{clearTimeout(timer);timer=setTimeout(()=>{size();if(reduced)draw(0)},150)})
})();
