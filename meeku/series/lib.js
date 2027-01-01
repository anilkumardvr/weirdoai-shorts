// Drawing tools for the series: camera, painted puppets, the robot, props. Every frame is a function of the time only.
const C=document.getElementById('c'),g=C.getContext('2d',{willReadFrequently:false}),W=1080,H=1920,TAU=Math.PI*2;
const INK='#24140e',NAVY='#071426',BLUE='#00BFFF',GOLD='#FFD700',CREAM='#f3e7cf';
const IM={};const load=(n,u)=>new Promise((ok,no)=>{const i=new Image;i.onload=()=>{IM[n]=i;ok()};i.onerror=()=>no(u);i.src=u});
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),mix=(a,b,u)=>a+(b-a)*u,p=(t,a,b)=>cl((t-a)/(b-a));
const io=u=>u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2,out=u=>1-Math.pow(1-u,3),inn=u=>u*u*u;
const back=u=>u<=0?0:u>=1?1:1+2.7*Math.pow(u-1,3)+1.7*Math.pow(u-1,2);
const spring=(u)=>u<=0?0:1-Math.exp(-6*u)*Math.cos(13*u);            // u in seconds*~1.6
const rnd=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)};
const S=(t,f=1,a=1,o=0)=>Math.sin(t*TAU*f+o)*a;
function at(x,y,s,r,f){g.save();g.translate(x,y);if(r)g.rotate(r);if(s!==1)Array.isArray(s)?g.scale(s[0],s[1]):g.scale(s,s);f();g.restore()}
function cam(z,cx,cy,r,f){g.save();g.translate(W/2,H/2);g.rotate(r||0);g.scale(z,z);g.translate(-cx,-cy);f();g.restore()}
const lg=(x0,y0,x1,y1,...s)=>{const q=g.createLinearGradient(x0,y0,x1,y1);s.forEach((c,i)=>q.addColorStop(i/(s.length-1),c));return q};
const rg=(x,y,r,...s)=>{const q=g.createRadialGradient(x,y,0,x,y,r);s.forEach((c,i)=>q.addColorStop(i/(s.length-1),c));return q};
function rr(x,y,w,h,r){g.beginPath();g.roundRect(x,y,w,h,r)}
function fs(fill,w=7,ink=INK){if(fill){g.fillStyle=fill;g.fill()}if(w){g.lineWidth=w;g.strokeStyle=ink;g.lineJoin='round';g.lineCap='round';g.stroke()}}
function box(x,y,w,h,r,fill,l=7){rr(x,y,w,h,r);fs(fill,l)}
function el(x,y,a,b,fill,l=7,r=0){g.beginPath();g.ellipse(x,y,a,b,r,0,TAU);fs(fill,l)}
function glow(x,y,r,c,a=1){g.save();g.globalCompositeOperation='lighter';g.globalAlpha*=a;g.fillStyle=rg(x,y,r,c,'rgba(0,0,0,0)');g.fillRect(x-r,y-r,2*r,2*r);g.restore()}
function shade(a){g.fillStyle=rg(W/2,H*.45,1250,'rgba(4,8,20,0)','rgba(4,8,20,0)','rgba(4,8,20,'+a+')');g.fillRect(0,0,W,H)}
// a painted figure that breathes, leans and bounces: drawn in thin rows
function puppet(n,x,y,h,o={}){const i=IM[n],s=h/i.height,w=i.width*s,N=48;
 at(x,y,[(o.flip?-1:1)*(o.sx||1),o.sy||1],o.r||0,()=>{for(let k=0;k<N;k++){const a=k/N,sh=i.height/N,v=Math.pow(1-a,1.6);
  const dx=(o.lean||0)*v*h+(o.wob||0)*Math.sin(a*5+(o.ph||0))*h*v;const b=1+(o.br||0)*Math.sin(a*Math.PI);
  g.drawImage(i,0,k*sh,i.width,Math.min(sh+1.5,i.height-k*sh),-w*b/2+dx,-h+a*h,w*b,h/N+1.2)}})}
function cover(n,z=1,dx=0,dy=0,blur=0){const i=IM[n],s=Math.max(W/i.width,H/i.height)*z;if(blur)g.filter=`blur(${blur}px)`;g.drawImage(i,W/2-i.width*s/2+dx,H/2-i.height*s/2+dy,i.width*s,i.height*s);g.filter='none'}
function text(s,x,y,size,fill='#fff',font='Rama',sw=.14,ink=NAVY,al='center'){g.font=`${font=='Noto'?700:400} ${size}px ${font},Noto,Int`;g.textAlign=al;g.textBaseline='middle';g.lineJoin='round';
 if(sw){g.strokeStyle=ink;g.lineWidth=size*sw*2;g.strokeText(s,x,y)}g.fillStyle=fill;g.fillText(s,x,y)}
function fitText(s,x,y,size,most,...a){g.font=`400 ${size}px Rama,Noto,Int`;const w=g.measureText(s).width;text(s,x,y,w>most?size*most/w:size,...a)}
function rays(cx,cy,n,c1,c2,rot){g.fillStyle=c1;g.fillRect(-300,-300,W+600,H+600);g.fillStyle=c2;for(let i=0;i<n;i++){const a=rot+i/n*TAU;g.beginPath();g.moveTo(cx,cy);g.lineTo(cx+2600*Math.cos(a),cy+2600*Math.sin(a));g.lineTo(cx+2600*Math.cos(a+TAU/n/2),cy+2600*Math.sin(a+TAU/n/2));g.fill()}}
function speed(cx,cy,t,n=60,c='rgba(255,255,255,.55)',r0=560){g.fillStyle=c;const f=Math.floor(t*15);for(let i=0;i<n;i++){const a=rnd(i+f*71)*TAU,r=r0+rnd(i*3+f)*420,w=.006+.014*rnd(i*7+f);g.beginPath();g.moveTo(cx+r*Math.cos(a),cy+r*1.35*Math.sin(a));g.lineTo(cx+2400*Math.cos(a-w),cy+2400*Math.sin(a-w));g.lineTo(cx+2400*Math.cos(a+w),cy+2400*Math.sin(a+w));g.fill()}}
function dust(t,n=40,c='255,220,140',up=40){for(let i=0;i<n;i++){const x=(rnd(i)*W+S(t,.1+.1*rnd(i+9),40,i))%W,y=((rnd(i+50)*H-t*up*(.4+rnd(i+3)))%H+H)%H,a=.25+.25*Math.sin(t*3+i);g.fillStyle=`rgba(${c},${a})`;g.beginPath();g.arc(x,y,2+4*rnd(i+7),0,TAU);g.fill()}}
function star(x,y,r,c,rot=0){g.fillStyle=c;g.beginPath();for(let i=0;i<8;i++){const q=i%2?r*.28:r,a=rot+i/8*TAU;g.lineTo(x+q*Math.cos(a),y+q*Math.sin(a))}g.closePath();g.fill()}
function burst(x,y,u,n=14,r=300,cs=[GOLD,BLUE,'#fff']){if(u<=0||u>=1)return;for(let i=0;i<n;i++){const a=i/n*TAU+rnd(i),d=r*out(u)*(.5+.6*rnd(i+5));star(x+d*Math.cos(a),y+d*Math.sin(a),34*(1-u)*(.5+rnd(i+2)),cs[i%cs.length],u*4)}}
function ring(x,y,r,a,c='255,255,255',w=10){g.strokeStyle=`rgba(${c},${a})`;g.lineWidth=w;g.beginPath();g.arc(x,y,r,0,TAU);g.stroke()}
function steam(x,y,t,s=1){g.lineCap='round';for(let k=0;k<3;k++){g.beginPath();for(let i=0;i<=12;i++){const u=i/12;g.lineTo(x+(k-1)*18*s+Math.sin(u*6+t*5+k*2)*12*s*u,y-u*110*s)}g.strokeStyle='rgba(255,255,255,.42)';g.lineWidth=8*s;g.stroke()}}
function cup(x,y,s,t,r=0){at(x,y,s,r,()=>{g.beginPath();g.arc(52,0,26,-1.3,1.3);g.lineWidth=22;g.strokeStyle=INK;g.stroke();g.lineWidth=10;g.strokeStyle='#e9dcc2';g.stroke();g.beginPath();g.moveTo(-52,-46);g.lineTo(52,-46);g.lineTo(42,46);g.quadraticCurveTo(0,58,-42,46);g.closePath();fs(lg(-50,0,50,0,'#fff8e6','#e9d9b6','#bda57a'),6);el(0,-46,52,13,'#5a2f17',6);g.fillStyle=BLUE;star(0,4,20,'#c7372f',0);});if(Math.abs(r)<.5)steam(x,y-54*s,t,s)}
// two-bone-like soft arm from a to b, then a mitten hand
function limb(ax,ay,bx,by,bend,w){const mx=(ax+bx)/2+bend*(by-ay)*.5,my=(ay+by)/2-bend*(bx-ax)*.5+Math.abs(bend)*60;g.beginPath();g.moveTo(ax,ay);g.quadraticCurveTo(mx,my,bx,by);g.lineCap='round';g.lineWidth=w+13;g.strokeStyle=INK;g.stroke();g.lineWidth=w;g.strokeStyle='#8fa3b4';g.stroke();g.lineWidth=w*.35;g.strokeStyle='#d5e2ea';g.stroke();
 for(let i=1;i<7;i++){const u=i/7,x=(1-u)*(1-u)*ax+2*u*(1-u)*mx+u*u*bx,y=(1-u)*(1-u)*ay+2*u*(1-u)*my+u*u*by,dx=2*(1-u)*(mx-ax)+2*u*(bx-mx),dy=2*(1-u)*(my-ay)+2*u*(by-my),l=Math.hypot(dx,dy)||1;g.beginPath();g.moveTo(x-dy/l*w/2,y+dx/l*w/2);g.lineTo(x+dy/l*w/2,y-dx/l*w/2);g.lineWidth=4;g.strokeStyle='#46586a';g.stroke()}}
function hand(x,y,r,open=1){at(x,y,1,r,()=>{el(0,0,36,34,lg(-30,-30,30,30,'#ffe9b0','#f0b429','#a86a12'),7);if(open){for(const a of[-.75,0,.75]){at(0,0,1,a,()=>box(-12,-66,24,46,12,lg(-12,0,12,0,'#ffe08a','#d8941c'),6))}at(0,0,1,1.75,()=>box(-11,-56,22,36,11,'#e9a92a',6));el(0,0,28,26,'#f2bb3d',0)}})}
/* the robot: (x,y) is the middle of its base. o: s, r, look[x,y], mouth 0..1, mood, aL/aR hand points, oL/oR open, tilt, legs, sq, tie */
function robot(x,y,o={}){const t=o.t||0,sq=o.sq||1,look=o.look||[0,0],tl=o.tilt||0;
 at(x,y,[(o.s||1)*(o.flip?-1:1)*(2-sq),(o.s||1)*sq],o.r||0,()=>{
 const aL=o.aL||[-215,-150],aR=o.aR||[215,-150];
 if(o.legs!==0){for(const k of[-1,1]){const st=o.walk?S(t,2.4,26,k>0?Math.PI:0):0;limb(k*62,-70,k*70+st,-8-Math.max(0,st)*.4,0,26);g.beginPath();g.ellipse(k*76+st,0-Math.max(0,st)*.4,58,28,0,0,TAU);fs(lg(0,-30,0,30,'#ffe08a','#e39f22','#8d5510'),7)}}
 if(!o.front)limb(-112,-262,aL[0],aL[1],-.5,30);
 // body
 g.beginPath();g.moveTo(-118,-300);g.bezierCurveTo(-170,-170,-130,-50,0,-50);g.bezierCurveTo(130,-50,170,-170,118,-300);g.quadraticCurveTo(0,-352,-118,-300);g.closePath();fs(lg(-150,-300,150,-60,'#fffdf4',CREAM,'#cdb891','#8d7a5c'),8);
 g.save();g.clip();g.fillStyle='rgba(255,176,60,.28)';g.beginPath();g.ellipse(150,-180,70,170,.1,0,TAU);g.fill();g.fillStyle='rgba(20,60,110,.18)';g.beginPath();g.ellipse(-130,-110,70,130,-.3,0,TAU);g.fill();g.restore();
 // waistcoat-like panel, tie, id card
 box(-62,-178,124,76,22,lg(0,-178,0,-100,'#27476b','#14263f'),6);for(let i=0;i<3;i++){const on=.45+.55*Math.abs(Math.sin(t*4+i*1.3));g.globalAlpha=on;el(-34+i*34,-140,11,11,[BLUE,GOLD,'#ff5b4a'][i],0);g.globalAlpha=1}
 if(o.tie!==0){const sw=S(t,1.1,.07);at(0,-306,1,sw,()=>{g.beginPath();g.moveTo(-20,0);g.lineTo(20,0);g.lineTo(12,24);g.lineTo(28,104);g.lineTo(0,130);g.lineTo(-28,104);g.lineTo(-12,24);g.closePath();fs(lg(-28,0,28,0,'#e2493c','#b3241d'),6);g.strokeStyle='rgba(255,215,0,.9)';g.lineWidth=6;for(const q of[48,76]){g.beginPath();g.moveTo(-17,q);g.lineTo(20,q+14);g.stroke()}})}
 el(-112,-262,30,30,lg(-140,-290,-90,-230,'#ffe08a','#d8941c'),7);el(112,-262,30,30,lg(90,-290,140,-230,'#ffe08a','#b97313'),7);
 // neck and head
 box(-34,-352,68,44,12,lg(-34,0,34,0,'#dfe9ef','#8fa3b4','#566a7b'),6);
 at(0,-340,1,tl,()=>{const by=S(t,1.3,4);g.translate(0,by);
  const sw=S(t,1.7,.1);at(0,-262,1,sw,()=>{g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(8,-36,0,-70);g.lineWidth=14;g.strokeStyle=INK;g.stroke();g.lineWidth=5;g.strokeStyle='#d5e2ea';g.stroke();el(0,-84,22,22,rg(-6,-90,30,'#fff',GOLD,'#e0701a'),7);glow(0,-84,90,'rgba(255,190,50,.8)',.5+.4*Math.sin(t*8))});
  for(const k of[-1,1])box(k*178-24,-184,48,104,20,lg(k*178-24,0,k*178+24,0,'#ffe08a','#d8941c','#8d5510'),7);
  box(-172,-262,344,256,92,lg(-170,-262,170,0,'#fffef8',CREAM,'#d8c39b','#98835f'),8);
  g.beginPath();g.ellipse(-80,-236,70,12,-.12,0,TAU);g.fillStyle='rgba(255,255,255,.9)';g.fill();
  box(-136,-216,272,168,62,lg(0,-216,0,-48,'#0b2238','#061220'),7);
  g.save();rr(-132,-212,264,160,58);g.clip();glow(0,-130,190,'rgba(0,150,230,.45)');
  const bl=(t%3.1)>2.98||o.blink,m=o.mood||'happy';g.shadowColor=BLUE;g.shadowBlur=24;g.fillStyle='#8ff0ff';g.strokeStyle='#8ff0ff';g.lineCap='round';
  for(const k of[-1,1]){const ex=k*58+look[0]*16,ey=-148+look[1]*12;if(bl||m=='joy'){g.lineWidth=12;g.beginPath();m=='joy'&&!bl?g.arc(ex,ey+10,24,Math.PI*1.1,Math.PI*1.9):(g.moveTo(ex-24,ey),g.lineTo(ex+24,ey));g.stroke()}else{const h=m=='wow'?36:28;g.beginPath();g.ellipse(ex,ey,24,h,0,0,TAU);g.fill();g.fillStyle='#fff';g.beginPath();g.arc(ex+8,ey-10,8,0,TAU);g.fill();g.fillStyle='#8ff0ff';if(m=='sly'||m=='evil'){g.shadowBlur=0;g.fillStyle='#081a2b';g.beginPath();g.moveTo(ex-40,ey-44);g.lineTo(ex+40,ey-44);g.lineTo(ex+40,ey-(k<0?2:24));g.lineTo(ex-40,ey-(k<0?24:2));g.fill();g.fillStyle='#8ff0ff';g.shadowBlur=24}}}
  const mo=o.mouth||0;g.lineWidth=10;g.beginPath();if(mo>.08){g.ellipse(look[0]*10,-88,30,8+22*mo,0,0,TAU);g.fill()}else{g.arc(look[0]*10,-108,34,.25*Math.PI,.75*Math.PI);g.stroke()}
  g.restore();g.beginPath();g.moveTo(-104,-190);g.quadraticCurveTo(-60,-208,0,-208);g.lineWidth=9;g.strokeStyle='rgba(255,255,255,.35)';g.stroke();
 });
 if(o.front)limb(-112,-262,aL[0],aL[1],-.5,30);limb(112,-262,aR[0],aR[1],.5,30);
 if(o.cup){cup(aR[0]-34,aR[1]-8,1,t,o.cupR||0)}hand(aL[0],aL[1],o.rL||0,o.oL!==0);hand(aR[0],aR[1],o.rR||0,o.oR!==0);
 })}
const talk=t=>{const v=Math.abs(Math.sin(t*17)*Math.sin(t*6.3+1));return v>.15?v:0};
function phone(x,y,s,r,draw){at(x,y,s,r,()=>{g.shadowColor='rgba(0,0,0,.6)';g.shadowBlur=50;g.shadowOffsetY=20;rr(-215,-430,430,860,66);g.fillStyle='#101722';g.fill();g.shadowColor='transparent';fs(lg(-215,0,215,0,'#4b5a6b','#131b28','#3a4757'),9);g.save();rr(-192,-406,384,812,46);g.clip();draw();g.restore();rr(-60,-394,120,26,13);g.fillStyle='#05080d';g.fill();g.beginPath();g.moveTo(-180,-300);g.lineTo(-60,-406);g.lineTo(0,-406);g.lineTo(-192,-200);g.fillStyle='rgba(255,255,255,.1)';g.fill()})}
function face(n,x,y,r,o={}){const i=IM[n],b=o.b||[0,0,i.width,i.height];g.save();g.beginPath();g.arc(x,y,r,0,TAU);g.clip();g.fillStyle=o.bg||'#274b6e';g.fillRect(x-r,y-r,2*r,2*r);const q=o.in||1;at(x,y,1,o.r||0,()=>g.drawImage(i,b[0],b[1],b[2],b[3],-r*q+(o.dx||0),-r*q+(o.dy||0),2*r*q,2*r*q));g.restore();g.beginPath();g.arc(x,y,r,0,TAU);g.lineWidth=o.w||14;g.strokeStyle=o.c||GOLD;g.stroke();g.beginPath();g.arc(x,y,r+(o.w||14)/2+3,0,TAU);g.lineWidth=5;g.strokeStyle=INK;g.stroke()}
function laptop(x,y,s,c='#aebccb'){at(x,y,s,0,()=>{g.beginPath();g.moveTo(-190,-230);g.lineTo(190,-230);g.lineTo(200,0);g.lineTo(-200,0);g.closePath();fs(lg(-190,-230,190,0,'#dfe7ee',c,'#6f8093'),8);star(0,-118,36,GOLD,0);glow(0,-118,90,'rgba(255,200,60,.5)');box(-240,-6,480,30,12,lg(0,-6,0,24,'#eef3f7','#7f90a2'),7)})}
function bubble(x,y,w,h,tail,fill='#fff8e8'){g.beginPath();g.roundRect(x-w/2,y-h/2,w,h,50);fs(fill,8);g.beginPath();g.moveTo(x+tail*w*.18,y+h/2-5);g.lineTo(x+tail*w*.34,y+h/2+66);g.lineTo(x+tail*w*.34,y+h/2-5);g.fillStyle=fill;g.fill();g.beginPath();g.moveTo(x+tail*w*.18,y+h/2);g.lineTo(x+tail*w*.34,y+h/2+66);g.lineTo(x+tail*w*.34,y+h/2);g.lineWidth=8;g.strokeStyle=INK;g.stroke()}
