// AI series, episode 1. Cut points in seconds; the voice times come from timeline.json.
let CUTS=[0,2.55,4.7,7.05,9.85,14.1,15.72,17.32,19.3,21.25,23.35,25.42,30.1,37.57,39.65,43.4,47.3,51.1,55.45,59];
let TR=['','push','zoom','iris','zoomin','push','pushup','push','zoom','push','iris','zoom','push','pushup','iris','push','zoom','iris','zoom'];
let TITLE=['AI మన ఉద్యోగాలను','తీసుకుంటుందా?'],MORE=[];
function office(t,par=0,night=0){ // a warm office: window with a city, shelves, lamp, plant
 g.fillStyle=lg(0,0,0,H,'#2b3f5e','#7a5236','#4a2c1c');g.fillRect(-300,-200,W+600,H+400);
 at(par*.3,0,1,0,()=>{box(560,150,620,760,20,'#5a341c',10);g.save();rr(584,174,572,712,10);g.clip();g.fillStyle=lg(0,174,0,886,'#2b6fb5','#f7b25e','#ffdf9a');g.fillRect(560,150,640,760);glow(880,640,330,'rgba(255,220,130,.9)');
  for(let i=0;i<11;i++){const h=130+260*rnd(i+4),x=570+i*58;g.fillStyle=i%2?'#5b4a6b':'#43395c';g.fillRect(x,886-h,64,h);g.fillStyle='rgba(255,224,130,.85)';for(let a=0;a<4;a++)for(let b=0;b<7;b++)if(rnd(i*31+a*7+b)>.5&&b*34+20<h)g.fillRect(x+8+a*13,886-h+16+b*34,8,14)}
  g.fillStyle='rgba(255,255,255,.35)';for(let i=0;i<3;i++){const x=(i*260+t*14)%800+500;g.beginPath();g.ellipse(x,270+i*60,90,20,0,0,TAU);g.fill()}g.restore();box(864,160,14,740,4,'#5a341c',5);box(570,500,600,14,4,'#5a341c',5)});
 at(par*.5,0,1,0,()=>{for(let r=0;r<3;r++){const y=470+r*210;for(let i=0;i<9;i++){const h=90+70*rnd(i+r*17),w=26+20*rnd(i*3+r);box(-10+i*52,y-h,w,h,5,['#a8432f','#2c5f7c','#c99a2e','#4d6b3c','#70406a'][Math.floor(rnd(i*5+r*3)*5)],5)}box(-40,y,520,26,6,lg(0,y,0,y+26,'#9a6236','#5a341c'),6)}});
 g.fillStyle='rgba(10,16,34,.28)';g.fillRect(-300,-200,W+600,H+400);glow(300,260,620,'rgba(255,170,70,.35)')}
function deskFront(y){box(-120,y,W+240,70,16,lg(0,y,0,y+70,'#c98746','#7c4620'),8);g.fillStyle=lg(0,y+70,0,H+200,'#7c4620','#3a1e10');g.fillRect(-120,y+70,W+240,H);g.strokeStyle='rgba(30,12,4,.45)';g.lineWidth=5;for(let i=0;i<5;i++){rr(-60+i*260,y+120,220,700,16);g.stroke()}}
function chair(x,y,s,sx=1){at(x,y,[s*sx,s],0,()=>{box(-165,-470,330,420,80,lg(-165,0,165,0,'#34557c','#1d3352','#0f1e33'),9);box(-130,-435,260,350,60,lg(0,-435,0,-90,'#3f6590','#22395a'),0);box(-16,-60,32,150,8,'#566a7b',7)})}
function boss(t,mad=1){const sh=mad?S(t,11,7):0;g.fillStyle=lg(0,-420,0,420,mad?'#7a1f1b':'#31567c',mad?'#2c0c12':'#16283f');g.fillRect(-620,-620,1240,1240);
 if(mad)for(let i=0;i<18;i++){const a=i/18*TAU+t*.6;g.fillStyle='rgba(255,120,60,.18)';g.beginPath();g.moveTo(0,-60);g.lineTo(900*Math.cos(a),900*Math.sin(a));g.lineTo(900*Math.cos(a+.17),900*Math.sin(a+.17));g.fill()}
 const m=talk(t);at(sh,40+S(t,5,mad?10:4),[1,1+.035*m],S(t,2.3,.05),()=>{g.beginPath();g.ellipse(80,420,330,330,0,0,TAU);g.fillStyle='#3f66a8';g.fill();g.drawImage(IM.bosscut,150,100,720,640,-255,-330,764,680);
  if(mad){for(const[x,y,a,b]of[[-147,-172,52,30],[-28,-146,62,34]]){g.save();g.translate(x,y);g.scale(a,b);g.fillStyle=rg(0,0,1,'#d98a50','#d98a50','rgba(217,138,80,0)');g.fillRect(-1,-1,2,2);g.restore()}
   g.fillStyle='#1c1210';g.beginPath();g.moveTo(-192,-186);g.quadraticCurveTo(-150,-176,-112,-134);g.quadraticCurveTo(-118,-118,-128,-124);g.quadraticCurveTo(-158,-154,-192,-162);g.fill();g.beginPath();g.moveTo(24,-182);g.quadraticCurveTo(-36,-168,-80,-122);g.quadraticCurveTo(-74,-104,-62,-110);g.quadraticCurveTo(-26,-144,28,-154);g.fill();
   for(const k of[-1,1])for(let n=0;n<3;n++){const u=((t*1.6+n/3)%1);el((k<0?-225:125)+k*u*110,-60-u*90,14+30*u,12+26*u,`rgba(255,255,255,${.75*(1-u)})`,0)}}})}
const LENS=[650,760];
let SC=[
// 0 he sleeps, the phone explodes into the picture
t=>{const k=p(t,.25,.5),sh=k*(t<2.3?1:0);cam(1.06+.1*t/2.5+.02*S(t,9)*sh,540+S(t,13,9)*sh,1000-60*t/2.5,S(t,7,.006)*sh,()=>{cover('bed');glow(900,300,520,'rgba(255,190,80,.35)',.7+.3*S(t,.7));
  for(let i=0;i<4;i++){const u=((t*.7+i*.25)%1);if(t<.9)text('z',560+u*190+S(u,1,24),470-u*330,60+70*u,`rgba(255,255,255,${(1-u)*(1-p(t,.5,.9))})`,'Int',.1)}});
 shade(.75);const u=spring(p(t,.0,1)*1.5),y=mix(2500,1120,u),b=Math.sin(t*60)*(Math.sin(t*9)>-.3?1:0);
 for(let i=0;i<3;i++){const q=((t*1.5+i/3)%1);ring(690,1100,300+q*560,(1-q)*.55*k,i%2?'0,191,255':'255,215,0',16*(1-q)+2)}
 phone(690+b*9,y,1.02,.1+b*.035,()=>{g.fillStyle=lg(0,-400,0,400,'#1d4468','#0a1830');g.fillRect(-200,-420,400,840);glow(0,-110,300,'rgba(0,191,255,.5)');g.save();g.translate(0,-90);g.beginPath();g.arc(0,0,140,0,TAU);g.clip();g.scale(.42,.42);boss(t,1);g.restore();ring(0,-90,146,1,'255,215,0',12);text('బాస్',0,-290,92,'#fff','Rama',.08);text('ఫోన్ చేస్తున్నారు...',0,112,34,'#bfe9ff','Noto',0);
  for(const[q,c]of[[-100,'#e5362c'],[100,'#25b15c']]){at(q,278+S(t,3,10,q),1,0,()=>{el(0,0,62,62,c,0);at(0,0,1,q<0?2.35:0,()=>{g.beginPath();g.arc(0,34,46,-2.5,-.64);g.lineWidth=20;g.strokeStyle='#fff';g.lineCap='round';g.stroke()})})}});
},
// 1 the boss shouts
t=>{const a=t-2.55;cam(1+.05*a+.014*S(t,12),540,960,S(t,1.3,.012),()=>{rays(540,800,16,'#8f2417','#b93a1f',t*.5);at(540,830,1.5+.05*S(t,4),0,()=>{g.save();g.beginPath();g.arc(0,0,345,0,TAU);g.clip();boss(t,1);g.restore();ring(0,0,350,1,'255,215,0',18);ring(0,0,366,1,'36,20,14',8)});
  for(let i=0;i<3;i++){const q=((t*2.2+i/3)%1);ring(540,830,560+q*420,(1-q)*.6,'255,240,200',22*(1-q))}});
 const e=back(p(a,.5,.85));at(655,335,e,-.04+S(t,6,.012),()=>{bubble(0,0,740,180,-1,'#fff8e8');text('ఆఫీస్‌కి రావద్దు!',0,6,94,'#c62a1c','Rama',.06,'#fff')});speed(540,830,t,46,'rgba(255,230,160,.35)',640)},
// 2 his shock
t=>{const a=t-4.7,z=mix(1.5,1,out(p(a,0,.35)))+.09*a,hit=p(t,6.25,6.45);cam(z+.12*back(hit),540,930,S(t,10,.008)*(1-p(a,.2,1)*.6),()=>{rays(540,820,18,'#0a1d3a','#123a68',-t*.35);glow(540,760,900,'rgba(0,160,255,.5)');
  puppet('shock',500+S(t,14,5),1960,1390,{br:.012*S(t,2),wob:.004*S(t,3),sy:1+.02*S(t,2)});
  for(let i=0;i<5;i++){const u=((t*1.1+i*.21)%1),s=i%2?-1:1,x=500+s*(250+u*210),y=720-90*Math.sin(u*Math.PI)+u*260;at(x,y,1-u*.5,s*.5,()=>{g.beginPath();g.moveTo(0,-34);g.quadraticCurveTo(28,10,0,24);g.quadraticCurveTo(-28,10,0,-34);fs('#9fe4ff',5)})}});
 const q=back(p(t,5.45,5.8));if(q>0)at(850,430,q*(1+.05*S(t,3)),.1+S(t,2,.03),()=>{glow(0,0,330,'rgba(0,191,255,.9)');g.shadowColor=BLUE;g.shadowBlur=50;text('AI',0,0,270,'#dff8ff','Int',.09,'#0077bb');g.shadowBlur=0});
 speed(540,860,t,40,'rgba(190,235,255,.3)',700)},
// 3 just imagine: the robot lands in his chair, inside a thought
t=>{const a=t-7.05,pop=back(p(a,.25,.7)),dive=inn(p(t,9.35,9.85));cam(1+.03*a+dive*1.5,mix(540,600,dive),mix(960,560,dive),0,()=>{g.fillStyle=lg(0,0,0,H,'#16335c','#3b2a52','#7c4a2c');g.fillRect(-200,-200,W+400,H+400);dust(t,46);glow(600,560,800,'rgba(255,200,100,.35)');
  puppet('idea',520,1985,1130,{lean:.02*S(t,.5),br:.008*S(t,1.1),r:S(t,.45,.012)});
  for(const[x,y,r,d]of[[420,868,20,.1],[450,815,32,.18]])at(x,y+S(t,1,6,x),back(p(a,d,d+.3)),0,()=>el(0,0,r,r,'#fffaf0',7));
  at(610,505+S(t,.6,8),pop*.86,S(t,.35,.014),()=>{const P=[[-300,40,170],[-210,-150,180],[0,-230,210],[220,-150,190],[310,50,170],[160,190,190],[-90,210,210]];for(const q of P)el(q[0],q[1],q[2]+S(t,.8,6,q[0]),q[2],'#fffaf0',16);for(const q of P)el(q[0],q[1],q[2]-3,q[2]-3,lg(0,-400,0,400,'#fffdf7','#ffe9bf'),0);el(0,0,330,270,'#fff6df',0);
   const land=p(t,8.55,8.9),sp=t<9.2?Math.cos(a*7)*(1-p(t,8.7,9.3))+p(t,8.7,9.3):1,sq=1-.24*Math.sin(p(t,8.88,9.2)*Math.PI);
   chair(0,310,.86,Math.abs(sp)<.12?.12:Math.abs(sp));
   if(land>0)robot(0,mix(-700,262,inn(land)),{t,s:.72,sq,mood:'joy',mouth:talk(t)*.8,aL:[-230,-330+S(t,3,40)],aR:[230,-330-S(t,3,40)],tilt:S(t,1.6,.08),legs:0});burst(0,130,p(t,8.88,9.5),16,420)})});},
// 4 the meeting
t=>{const a=t-9.85;const turn=p(t,11.7,12.15),z=mix(1.16,1,io(p(a,0,1.1)))+.04*p(t,12,14.1);cam(z,mix(470,540,p(a,0,1.5)),mix(1010,930,p(a,0,1.5)),0,()=>{office(t,-30*a);
  const on=back(p(t,11.75,12.15));if(on>0)at(715,520,[1,on],0,()=>{box(-325,-230,650,460,30,'#121c2b',12);g.save();rr(-300,-205,600,410,16);g.clip();at(-20,20,.62,0,()=>boss(t,0));g.restore();el(262,-180,11,11,Math.sin(t*6)>0?'#ff3b30':'#701512',0);text('LIVE',200,-180,28,'#fff','Int',.1);for(let i=0;i<3;i++)el(-60+i*60,178,20,20,['#e5362c','#e9eef3','#25b15c'][i],0);g.fillStyle='rgba(255,255,255,.08)';g.beginPath();g.moveTo(-300,-205);g.lineTo(-40,-205);g.lineTo(-300,140);g.fill()});
  chair(390,1330,1.15);const sip=p(t,10.1,10.5)*(1-p(t,11.5,11.8)),g1=p(t,12.1,12.4);
  robot(390,1420,{t,s:1.12,legs:0,front:1,look:[mix(0,.9,turn),mix(.1,-.5,turn)],tilt:mix(S(t,1,.05)-.1*sip,.1+S(t,2.2,.05),turn),mood:sip>.5&&t<11.5?'joy':turn>.5?'happy':'sly',mouth:turn>.6?talk(t):0,cup:1,
   aR:[mix(210,62,io(sip)),mix(-190,-400,io(sip))],cupR:-.35*sip,oR:0,aL:[mix(-210,-250,g1),mix(-150,-420+S(t,2.4,60),g1)],rL:g1*(-.3+S(t,2.4,.25))});
  deskFront(1330);laptop(690,1345,.82);for(let i=0;i<5;i++)box(90-i*3+S(i,.3,6),1316-i*20,170,20,4,i%2?'#fff3d6':'#f2dfb4',5);
  // he peeps in from the side and cannot believe it
  const u=back(p(t,12.5,12.95));if(u>0)puppet('shock',mix(1500,900,u)+S(t,9,3),1930,560,{flip:1,wob:.006*S(t,4),br:.01*S(t,3)})});dust(t,20);shade(.5)},
// 5 writes code
t=>{const a=t-14.1;cam(1.02+.08*a,540,930,S(t,.6,.015),()=>{g.fillStyle=lg(0,0,0,H,'#04101f','#0b2f55','#071426');g.fillRect(-200,-200,W+400,H+400);g.strokeStyle='rgba(0,191,255,.16)';g.lineWidth=3;for(let i=-4;i<16;i++){g.beginPath();g.moveTo(540+(i-6)*60,900);g.lineTo(540+(i-6)*420,2100);g.stroke()}for(let i=0;i<9;i++){const y=900+Math.pow(((i/9+t*.4)%1),2)*1150;g.beginPath();g.moveTo(-200,y);g.lineTo(1300,y);g.stroke()}
  at(560,660,back(p(a,0,.3)),-.03+S(t,.5,.01),()=>{g.shadowColor=BLUE;g.shadowBlur=40;box(-430,-300,860,620,34,'rgba(5,24,46,.94)',0);g.shadowBlur=0;rr(-430,-300,860,620,34);g.lineWidth=8;g.strokeStyle=BLUE;g.stroke();for(let i=0;i<3;i++)el(-386+i*44,-258,13,13,['#ff5b4a',GOLD,'#3ad07a'][i],0);
   g.save();rr(-420,-220,840,530,20);g.clip();const sc=a*420;for(let r=0;r<26;r++){const y=-180+r*52-Math.max(0,sc-430);let x=-380+[0,1,2,2,1,2,3,2,1,0][r%10]*46;const seen=sc-r*42;if(seen<0)continue;for(let k=0;k<4;k++){const w=60+130*rnd(r*9+k);g.fillStyle=['#62d8ff',GOLD,'#ff8f6b','#a6f08a','#d7e6ff'][Math.floor(rnd(r*5+k*3)*5)];if(k*60<seen*3){rr(x,y-13,Math.min(w,seen*3-k*60),26,13);g.fill()}x+=w+20}}g.restore();text('</>',330,-258,40,BLUE,'Int',0)});
  const k=Math.floor(t*22);robot(540,1480,{t,s:1.1,front:1,legs:0,mood:'sly',look:[S(t,2.5,.7),.5],aL:[-110+rnd(k)*70,-95-rnd(k+3)*46],aR:[110-rnd(k+5)*70,-95-rnd(k+8)*46],oL:0,oR:0,tilt:S(t,2,.05)});laptop(540,1560,1.3,'#8ea4ba');
  for(let i=0;i<9;i++){const u=((t*1.6+i*.13)%1);text(['{','}','<','/','>',';','#','=','+'][i],540+(rnd(i)-.5)*700*(.4+u),1230-u*560,54*(1-u*.4),`rgba(120,220,255,${1-u})`,'Int',0)}});shade(.6)},
// 6 makes videos
t=>{const a=t-15.72;cam(1.02+.07*a,540,930,S(t,.6,-.014),()=>{g.fillStyle=lg(0,0,0,H,'#3b0f2c','#a33a2b','#2a0e1c');g.fillRect(-200,-200,W+400,H+400);for(const k of[-1,1]){at(540+k*470,90,1,k*(.42+S(t,.5,.1)),()=>{g.fillStyle=lg(0,0,0,1300,'rgba(255,236,170,.6)','rgba(255,236,170,0)');g.beginPath();g.moveTo(-40,0);g.lineTo(40,0);g.lineTo(270,1300);g.lineTo(-270,1300);g.fill()})}
  for(const[y,d,ns]of[[330,-1,['bed','street','vault','desk']],[640,1,['desk','vault','bed','street']]])at(540,y,1,-.05,()=>{g.fillStyle='#120a10';g.fillRect(-900,-165,1800,330);for(let i=-3;i<8;i++){const x=((i*300+d*t*330)%2400+2400)%2400-900;g.fillStyle='#fff1d0';for(let q=0;q<4;q++){rr(x+q*75,-152,38,24,6);g.fill();rr(x+q*75,128,38,24,6);g.fill()}const im=IM[ns[((i%4)+4)%4]];g.drawImage(im,90,260,900,780,x,-112,280,224)}});
  const clap=Math.abs(Math.sin(p(a,.05,.4)*Math.PI));robot(540,1560,{t,s:1.16,legs:0,mood:'wow',mouth:.5+.5*talk(t),aL:[-235,-330+S(t,2,16)],aR:[225,-400+S(t,2.3,20)],oL:0,oR:0,tilt:S(t,1.8,.09)});
  at(268,1130+S(t,2,18),1.15,-.14,()=>{box(-130,-60,260,180,14,'#1a1f2b',8);at(-130,-62,1,-.5*clap,()=>{box(0,-50,262,46,8,'#1a1f2b',8);g.save();rr(2,-48,258,42,6);g.clip();g.fillStyle='#fff';for(let i=0;i<5;i++){g.beginPath();g.moveTo(i*60,-4);g.lineTo(i*60+28,-50);g.lineTo(i*60+56,-50);g.lineTo(i*60+28,-4);g.fill()}g.restore()});g.beginPath();g.moveTo(-28,-20);g.lineTo(44,30);g.lineTo(-28,80);g.closePath();fs(GOLD,6)});
  at(810,1105+S(t,2.3,22),1,.05,()=>{box(-95,-60,190,125,20,'#263345',8);el(-105,2,52,52,lg(-150,-50,-60,50,'#8fdcff','#0b3b63'),9);el(-40,-96,46,46,'#3a4a5f',8);el(50,-96,46,46,'#3a4a5f',8);for(const x of[-40,50])at(x,-96,1,t*6,()=>{g.fillStyle='#cfd9e2';for(let i=0;i<3;i++){g.beginPath();g.arc(24*Math.cos(i*2.09),24*Math.sin(i*2.09),9,0,TAU);g.fill()}});el(62,-28,11,11,Math.sin(t*9)>0?'#ff3b30':'#5a1210',0)})});shade(.55)},
// 7 talks like people
t=>{const a=t-17.32;cam(1.03+.04*a,540,940,0,()=>{g.fillStyle=lg(0,0,0,H,'#f2a04a','#c9583a','#3d1c3a');g.fillRect(-200,-200,W+400,H+400);glow(540,500,800,'rgba(255,235,160,.7)');for(let i=0;i<9;i++)box(-60+i*140,760-180*rnd(i+2),120,1300,10,i%2?'rgba(70,30,70,.5)':'rgba(95,40,70,.45)',0);g.fillStyle=lg(0,1480,0,H,'#6b3350','#2a1228');g.fillRect(-200,1500,W+400,800);
  const r=p(a,0,.45);puppet('whisper',mix(-400,285,out(r)),1990,1180,{lean:.02*S(t,1.2),br:.01*S(t,2),r:S(t,.9,.014)});
  robot(mix(1500,800,out(r)),1630,{t,s:1.02,mood:'happy',look:[-.9,-.1],mouth:talk(t),aL:[-230,-300+S(t,2.1,55)],rL:-.4,aR:[215,-200+S(t,1.4,30)],tilt:-.06+S(t,1.9,.07)});
  at(600,330,back(p(a,.25,.55)),-.05+S(t,.8,.015),()=>{bubble(0,0,500,210,-1);for(let i=0;i<9;i++){const h=18+80*Math.abs(Math.sin(t*9+i*1.1));box(-170+i*42-9,-h/2,20,h,10,'#d1492e',0)}});
  at(745,640,back(p(a,.65,.95)),.05+S(t,.8,.015,2),()=>{bubble(0,0,520,210,1,'#dff6ff');for(let i=0;i<9;i++){const h=18+90*Math.abs(Math.sin(t*10+i*1.5+1));box(-170+i*42-9,-h/2,20,h,10,'#007fc4',0)}})});shade(.4)},
// 8 some jobs shrink: a hill of paper work disappears
t=>{const a=t-19.3,eat=io(p(t,20.05,21.15));cam(1.04,540,960,0,()=>{office(t,10*a);
  const n=Math.round(mix(26,3,eat));chairless();function chairless(){puppet('shock',265,1400,760,{lean:.012*S(t,1),br:.008*S(t,2),r:S(t,3,.01)})}
  for(let i=0;i<n;i++){const s=S(t,1.3,i*.55,i*.3);box(600-(i%3)*12+s,1290-i*31,330,32,6,i%4==0?'#e7b64e':i%2?'#fff6df':'#eadbb6',6);g.fillStyle='rgba(60,40,30,.35)';g.fillRect(640+s,1302-i*31,170,5)}
  for(let i=0;i<20;i++){const u=p(t,20.05+i*.05,20.5+i*.05);if(u>0&&u<1){const y0=1290-(25-i)*31,x=mix(760,1000,u)+S(u,1,70),y=mix(y0,700,u)-180*Math.sin(u*Math.PI);at(x,y,1-u*.85,u*7,()=>box(-120,-80,240,160,6,'#fff6df',6))}}
  deskFront(1322);robot(900,1040,{t,s:.62,legs:0,mood:t>20&&t<21.1?'wow':'happy',mouth:t>20&&t<21.1?1:0,look:[-.6,.5],aL:[-215,-250+S(t,3,40)],aR:[215,-250-S(t,3,40)],tilt:S(t,2.4,.1)});
  const q=back(p(t,20.35,20.7));at(440,420,q,S(t,1,.03),()=>{el(0,0,150,150,lg(0,-150,0,150,'#ff7a5c','#b9261b'),11);at(0,S(t,2,12),1,0,()=>{g.beginPath();g.moveTo(-30,-86);g.lineTo(30,-86);g.lineTo(30,6);g.lineTo(78,6);g.lineTo(0,92);g.lineTo(-78,6);g.lineTo(-30,6);g.closePath();fs('#fff',8)})})});shade(.5)},
// 9 others change: farmer, teacher, office worker get a new tool
t=>{const a=t-21.25;cam(1+.03*a,540,930,0,()=>{g.fillStyle=lg(0,0,0,H,'#0c2a4c','#155f84','#0a1e38');g.fillRect(-200,-200,W+400,H+400);g.globalAlpha=.35;rays2();g.globalAlpha=1;function rays2(){for(let i=0;i<14;i++){const q=i/14*TAU+t*.25;g.fillStyle='rgba(120,220,255,.22)';g.beginPath();g.moveTo(540,800);g.lineTo(540+2000*Math.cos(q),800+2000*Math.sin(q));g.lineTo(540+2000*Math.cos(q+.22),800+2000*Math.sin(q+.22));g.fill()}}
  const R=[['father',300,430,'sickle','drone'],['mother',780,760,'board','tablet'],['me',300,1090,'pen','bot']];R.forEach(([n,x,y,o,w],i)=>{const d=i*.22,e=back(p(a,d,d+.35)),ch=p(t,21.95+i*.3,22.3+i*.3),s=x<540?1:-1;if(e<=0)return;
   at(x,y,e*(1+.05*Math.sin(ch*Math.PI)),0,()=>{ring(0,0,216,.25+.5*Math.sin(ch*Math.PI),'0,191,255',30);face(n,0,0,188,{r:S(t,.9,.03,i),dy:S(t,1.3,4,i),in:1.06,c:ch>.5?BLUE:GOLD})});
   at(x+s*390,y+S(t,1.2,10,i),e*Math.max(.02,Math.abs(Math.cos(ch*Math.PI))),0,()=>{el(0,0,126,126,ch>.5?lg(0,-120,0,120,'#d9f6ff','#63bfe8'):lg(0,-120,0,120,'#ffeec2','#d99b3c'),10);tool(ch>.5?w:o,t)});
   if(ch>0)burst(x+s*390,y,p(ch,.3,1),12,240);for(let k=0;k<3;k++){const u=((t*1.4+k/3)%1);el(x+s*(216+u*40),y,7,7,`rgba(255,255,255,${Math.sin(u*3.14)*e})`,0)}})});shade(.45)},
// 10 new chances: into the light
t=>{const a=t-23.35,z=1.05+.12*a+1.6*inn(p(t,24.75,25.42));cam(z,mix(540,600,p(a,0,2)),mix(960,980,p(a,0,2)),0,()=>{cover('vault');glow(590,930,640,'rgba(120,235,255,.75)',.6+.3*S(t,1.4));
  const I=['gear','bulb','chart','heart','star','note'];I.forEach((n,i)=>{const u=p(t,23.6+i*.14,24.9+i*.12);if(u>0){const q=out(u),an=-2.9+i*.56;at(590+q*470*Math.cos(an),900+q*600*Math.sin(an)+S(t,1,10,i),back(Math.min(1,u*2.2))*.95,S(t,.9,.14,i),()=>{el(0,0,76,76,['#ffb33c','#fff0b0','#8df0b0','#ff9ba8','#9fdcff','#d9b8ff'][i],8);icon(n)})}})});dust(t,50,'200,250,255',120);g.fillStyle=`rgba(225,250,255,${inn(p(t,24.9,25.42))})`;g.fillRect(0,0,W,H)},
// who is hit most: the robot races through forms, the needle climbs
t=>{const a=t-25.42,v=io(p(t,26.1,28.6))+S(t,5,.012);cam(1.02+.02*a,540,950,0,()=>{office(t,6*a);
  at(560,520,back(p(a,.1,.5)),0,()=>{el(0,0,352,352,lg(0,-340,0,340,'#223a58','#0c1a2e'),12);for(let i=0;i<30;i++){const q=Math.PI*(1+i/30);g.beginPath();g.arc(0,40,270,q,q+Math.PI/30+.01);g.lineWidth=70;g.strokeStyle=`hsl(${130-i*4.4},75%,${i/30<v?56:24}%)`;g.stroke()}
   at(0,40,1,-Math.PI/2+Math.PI*cl(v*.9,0,1),()=>{g.beginPath();g.moveTo(-15,0);g.lineTo(0,-262);g.lineTo(15,0);g.closePath();fs('#fff',7)});el(0,40,36,36,lg(0,0,0,80,'#ffe08a','#b97313'),8);text('ప్రభావం',0,142,70,'#fff','Rama',.06);const q=back(p(t,28.1,28.5));if(q>0)at(0,232,q*(1+.05*S(t,3)),0,()=>text('ఎక్కువ!',0,0,84,'#ff8a5c','Rama',.08))});
  const k=Math.floor(t*20);robot(540,1420,{t,s:.9,legs:0,front:1,mood:'happy',look:[S(t,2.5,.8),.6],aL:[-150+rnd(k)*80,-110-rnd(k+3)*50],aR:[150-rnd(k+5)*80,-110-rnd(k+8)*50],tilt:S(t,2.2,.06)});
  for(let i=0;i<10;i++){const u=((t*1.1+i/10)%1),x=mix(-80,1160,u),y=1258-Math.sin(u*Math.PI)*50;at(x,y,.62,S(u,1,.6),()=>{box(-80,-100,160,200,10,'#fff6df',8);g.fillStyle='rgba(60,40,30,.4)';for(let r=0;r<4;r++)g.fillRect(-54,-66+r*32,r%2?70:106,9);if(u>.5)text('✓',20,48,90,'#1f9d57','Int',0)})}
  deskFront(1322);for(const[n,x,d]of[['డేటా ఎంట్రీ',285,26.35],['క్లర్క్ పని',795,27.3]]){const q=back(p(t,d,d+.35));if(q>0)at(x,1610,q,S(t,.8,.015,x),()=>{box(-225,-75,450,150,30,lg(0,-75,0,75,'#fff8e8','#f0cf8c'),9);fitText(n,0,6,84,390,'#8d2418','Rama',0)})}});shade(.45)},
// the numbers for 2030
t=>{const a=t-30.1,d=io(p(t,32.2,33.3)),u=io(p(t,34.8,36.2)),B=1290;cam(1+.008*a+.02*u,540,950,0,()=>{g.fillStyle=lg(0,0,0,H,'#0b2346','#175a86','#0a1a33');g.fillRect(-200,-200,W+400,H+400);glow(540,760,900,'rgba(0,170,255,.28)');dust(t,40,'190,235,255',60);
  at(620,262,back(p(a,.05,.4)),0,()=>{text('2030',0,0,190,GOLD,'Int',.1)});
  g.fillStyle=lg(0,B,0,H,'#14406a','#06101f');g.fillRect(-200,B,W+400,900);box(-60,B-8,W+120,20,8,'#7fd0ff',6);
  const bar=(x,h,c1,c2,c3)=>{if(h<6)return;g.beginPath();g.moveTo(x+120,B-8);g.lineTo(x+168,B-44);g.lineTo(x+168,B-h-36);g.lineTo(x+120,B-h);g.fillStyle=c3;g.fill();fs(null,8);box(x-120,B-h,240,h-4,14,lg(x-120,0,x+120,0,c1,c2),9);g.fillStyle=c1;g.beginPath();g.moveTo(x-112,B-h);g.lineTo(x-66,B-h-36);g.lineTo(x+168,B-h-36);g.lineTo(x+120,B-h);g.closePath();g.fill();fs(null,8)};
  for(const[x,h,k]of[[270,330,1-d],[745,624,1-u]]){const q=out(p(a,.3+x/2000,.8+x/2000));if(k>.02){g.globalAlpha=k*.9;g.setLineDash([26,20]);g.lineDashOffset=-t*60;rr(x-120,B-h*q-8,240,h*q,14);g.lineWidth=8;g.strokeStyle='#9fe0ff';g.stroke();g.setLineDash([]);at(x,B-h*q*.5,1+S(t,1.5,.06,x),S(t,1,.06),()=>text('?',0,0,170*q,'#dff4ff','Int',.06));g.globalAlpha=1}}
  bar(270,330*d,'#ff8f70','#d33a25','#8d1d12');bar(745,624*u,'#7ff0a6','#1fa35a','#0e6435');
  if(d>0){at(290,B-330*d-118,back(p(t,32.3,32.7)),0,()=>{text(Math.round(9*d)+' కోట్లు',0,0,110,'#fff')});at(270,B-120,p(t,33.5,33.8),0,()=>text('పోవచ్చు',0,0,64,'#fff','Rama',.07,'#7a1a10'))}
  if(u>0){at(770,B-624*u-(118),back(p(t,34.9,35.3)),0,()=>text(Math.round(17*u)+' కోట్లు',0,0,124,GOLD));at(745,B-120,p(t,35.8,36.1),0,()=>text('రావచ్చు',0,0,64,'#fff','Rama',.07,'#0b4a28'))}
  for(let i=0;i<7;i++){const q=p(t,32.5+i*.16,33.6+i*.16);if(q>0&&q<1)at(270+(rnd(i)-.5)*330,B-330-S(q,.5,140)+q*260,(1-q)*.8,q*5,()=>{box(-46,-30,92,70,10,'#8a5226',7);box(-18,-46,36,18,6,null,7)})}
  burst(770,B-640,p(t,36,36.9),20,420);
  const r=back(p(t,35.3,35.8));if(r>0)puppet('joy',330,mix(2500,1905,r),500,{r:S(t,1.6,.05),sy:1+.03*S(t,3.2)});
  robot(840,1890,{t,s:.64,mood:t>34.9?'joy':t>32.3?'wow':'happy',look:[t>34.9?-.1:-.7,-.9],aL:[-225,t>34.9?-390+S(t,2.6,50):-190],rL:-.2,aR:[225,t>34.9?-390-S(t,2.6,50):-190],tilt:S(t,1.4,.08),mouth:t>32.3&&t<33.6?.9:0});
  at(300,455,p(a,.6,1),0,()=>{text('అంచనా: WEF, 2025',0,0,40,'#cfeaff','Noto',.08);text('AI ఒక్కటే కాదు,',0,62,40,'#cfeaff','Noto',.08);text('అన్ని మార్పులూ కలిపి',0,118,40,'#cfeaff','Noto',.08)})})},
// 11 the monster in the dark is only a small robot
t=>{const a=t-25.42,l=p(t,26.55,26.75);cam(1.03+.03*S(t,.5),540,960,0,()=>{office(t,0);if(l<1){g.fillStyle=`rgba(24,44,96,${.72*(1-l)})`;g.fillRect(-200,-200,W+400,H+400)}
  if(l<1){g.globalAlpha=1-l;g.save();const gr=1+.05*a+.012*S(t,6);at(690,1500,gr,0,()=>{g.fillStyle='#04060f';rr(-420,-1230,840,600,200);g.fill();rr(-330,-650,660,900,220);g.fill();for(const k of[-1,1]){g.lineWidth=96;g.strokeStyle='#04060f';g.lineCap='round';g.beginPath();g.moveTo(k*300,-480);g.quadraticCurveTo(k*560,-620,k*(470+S(t,2,22)),-900);g.stroke();for(let i=-1;i<2;i++){g.lineWidth=36;g.beginPath();g.moveTo(k*470,-900);g.lineTo(k*470+i*80,-1040);g.stroke()}glow(k*170,-960,190,'rgba(255,50,20,.9)');g.fillStyle='#ff5a2c';g.beginPath();g.moveTo(k*70,-920);g.lineTo(k*260,-1010);g.lineTo(k*240,-890);g.fill()}g.fillStyle='#ff5a2c';g.beginPath();for(let i=0;i<=10;i++)g.lineTo(-200+i*40,-760+(i%2?34:-16));for(let i=10;i>=0;i--)g.lineTo(-200+i*40,-735+(i%2?46:10));g.fill()});g.restore();g.globalAlpha=1}
  else{glow(740,980,620,'rgba(255,230,160,.45)')}
  g.fillStyle=l<.5?'#070b18':lg(0,1560,0,H,'#8a4d27','#3e2113');g.fillRect(-200,1580,W+400,700);
  l<1?puppet('shock',320+S(t,15,6),1990,1000,{r:-.03}):puppet('worry',310,2060,1180,{sy:1+.012*S(t,1.5),lean:.012*S(t,.8)});
  const hop=Math.abs(S(t,1.9,46));robot(810,1610-(l<1?0:hop),{t,s:.56,mood:l<1?'evil':'joy',sq:l<1?1:1-.1*(1-hop/46),aL:[-225,-340+S(t,3.3,60)],rL:-.3,aR:[225,-200],mouth:l<1?0:.7,tilt:S(t,1.9,.1),cup:1,oR:0});
  if(l<1){g.fillStyle=`rgba(4,8,24,${.25*(1-l)})`;g.fillRect(-200,-200,W+400,H+400)}burst(810,1380,p(t,26.6,27.3),18,460)});if(l>0&&l<1){g.fillStyle=`rgba(255,250,220,${1-l})`;g.fillRect(0,0,W,H)}if(l<.5)shade(.7)},
// 12 he learns, side by side with the robot
t=>{const a=t-27.5,win=p(t,29.9,30.2);cam(mix(1.18,1.02,io(p(a,0,1.3)))+.05*p(t,29.9,31.3),540,mix(900,960,p(a,0,1)),0,()=>{cover('desk',1.1,-50,0);glow(820,420,640,'rgba(255,190,90,.4)');g.fillStyle='rgba(20,10,10,.15)';g.fillRect(-100,-100,1300,2200);
  // the painted table already holds him; the laptop stands over the two cups
  const pt=io(p(t,28.1,28.5));robot(880,1400,{t,s:.8,legs:0,look:[-.9,.35],mouth:talk(t)*(1-win),mood:win>.3?'joy':'happy',aL:[mix(-210,-265,pt)+S(t,2,12),mix(-150,-120,pt)-win*330],rL:mix(-1.2,-.2,win),aR:[225,mix(-150,-440,win)+S(t,3,20)*win],tilt:-.07+S(t,1.5,.05)});
  g.drawImage(IM.desk,60,1342,1020,578,-104+60*1.1,1342*1.1-96,1020*1.1,578*1.1);
  laptop(430,1480,1.36,'#b9c7d4');
  const C0=[[165,520,'bulb','#fff0b0'],[905,300,'gear','#9fdcff'],[900,580,'chart','#8df0b0']];C0.forEach(([x,y,n,c],i)=>{const u=back(p(t,28.5+i*.45,28.85+i*.45));if(u>0){at(x,y+S(t,.9,12,i*2),u*1.25,S(t,.7,.08,i),()=>{el(0,0,80,80,c,9);icon(n)});burst(x,y,p(t,28.55+i*.45,29.2+i*.45),10,210)}});
  for(let i=0;i<14;i++){const u=((t*.55+rnd(i))%1);star(385+(rnd(i+3)-.5)*460,1200-u*760,20*Math.sin(u*Math.PI),i%2?GOLD:'#9fe8ff',t*2+i)}
  burst(560,880,p(t,29.95,30.8),22,640)});dust(t,30)},
// try one small task today
t=>{const a=t-43.4,N=[['ఈమెయిల్ రాయడం',44.3],['నోట్స్ సారాంశం',45.1],['ప్లాన్ తయారీ',45.9]];cam(1.02+.02*a,540,950,0,()=>{g.fillStyle=lg(0,0,0,H,'#ffcf73','#ee8f4a','#7c3550');g.fillRect(-200,-200,W+400,H+400);g.globalAlpha=.5;for(let i=0;i<14;i++){const q=i/14*TAU+t*.2;g.fillStyle='rgba(255,245,200,.35)';g.beginPath();g.moveTo(600,620);g.lineTo(600+2000*Math.cos(q),620+2000*Math.sin(q));g.lineTo(600+2000*Math.cos(q+.2),620+2000*Math.sin(q+.2));g.fill()}g.globalAlpha=1;
  at(650,545,back(p(a,.05,.45)),.02+S(t,.5,.008),()=>{g.shadowColor='rgba(60,20,20,.5)';g.shadowBlur=40;g.shadowOffsetY=18;box(-370,-330,740,660,44,'#fffaf0',0);g.shadowColor='transparent';rr(-370,-330,740,660,44);fs(null,10);rr(-370,-330,740,140,[44,44,0,0]);fs(lg(0,-330,0,-190,'#1e78c8','#0d4a8a'),10);text('ఈరోజే ఒక్కటి!',0,-256,84,'#fff','Rama',.05);
   N.forEach(([n,d],i)=>{const y=-100+i*140,q=p(a,.25+i*.12,.5+i*.12),c=back(p(t,d,d+.3));g.globalAlpha=q;box(-325,y-40,80,80,18,c>0?'#25b15c':'#fff',8);text(n,-205,y+4,66,'#3a2418','Rama',0,INK,'left');g.globalAlpha=1;if(c>0){at(-285,y,c,0,()=>{g.beginPath();g.moveTo(-22,0);g.lineTo(-6,18);g.lineTo(26,-22);g.lineWidth=14;g.strokeStyle='#fff';g.lineCap='round';g.stroke()});burst(-285,y,p(t,d+.05,d+.7),10,170)}})});
  puppet('idea',320,1965,1060,{lean:.018*S(t,.8),br:.008*S(t,1.5),r:S(t,.5,.01)});
  const w=p(a,.2,.7);robot(mix(1400,850,out(w)),1640,{t,s:.86,mood:t>45.9?'joy':'happy',look:[-.5,-.7],mouth:talk(t)*.7,walk:w<1,aL:[-205,-400+S(t,2.2,30)],rL:-.3,aR:[215,-190+S(t,1.6,20)],tilt:S(t,1.5,.07)})});shade(.35)},
// but check it yourself
t=>{const a=t-47.3,ok=p(t,49.75,50.0);cam(1.02+.02*a,540,960,0,()=>{cover('lens',1.06,0,-10*a);g.fillStyle='rgba(8,16,36,.18)';g.fillRect(-100,-100,1300,2200);
  const mx=LENS[0],my=LENS[1];if(t>48.25){if(ok<=0)at(mx,my,back(p(t,48.25,48.55))*(1+.05*S(t,4)),S(t,3,.05),()=>{g.lineCap='round';for(const[w,c]of[[62,INK],[40,'#ef3b2a']]){g.beginPath();g.moveTo(-62,-62);g.lineTo(62,62);g.moveTo(62,-62);g.lineTo(-62,62);g.lineWidth=w;g.strokeStyle=c;g.stroke()}});else{at(mx,my,back(ok),0,()=>{g.lineCap='round';g.lineJoin='round';for(const[w,c]of[[62,INK],[40,'#25b15c']]){g.beginPath();g.moveTo(-76,0);g.lineTo(-18,58);g.lineTo(84,-62);g.lineWidth=w;g.strokeStyle=c;g.stroke()}});burst(mx,my,p(t,49.8,50.7),18,460)}}
  const q=back(p(a,.15,.5));at(650,262,q,S(t,.7,.012),()=>{const good=ok>0;box(-350,-95,700,190,48,good?lg(0,-95,0,95,'#3fd07c','#168a48'):lg(0,-95,0,95,'#ff7a5c','#c22d1c'),10);fitText(good?'మీరే చెక్ చేయండి!':'AI తప్పు చెప్పొచ్చు!',0,6,92,620,'#fff','Rama',.05)});
  robot(890,1790,{t,s:.62,mood:ok>0?'joy':t>48.25?'wow':'happy',look:[-.4,-.8],mouth:t>48.25&&ok<=0?.8:0,aL:[-215,ok>0?-380+S(t,2.6,50):-250],rL:-.2,aR:[215,ok>0?-380-S(t,2.6,50):-250],tilt:t>48.25&&ok<=0?S(t,7,.05):S(t,1.5,.08)})});shade(.4)},
// 13 the question
t=>{const a=t-31.35,i=(Math.floor(a*30)%150)+12;cam(1.03+.045*a,540,930,0,()=>{g.drawImage(IM['e'+i]||IM.e12,0,0,W,H);
  const u=back(p(t,32.3,32.75));robot(930,mix(2300,1420,u),{t,s:.66,look:[-.8,-.5],mood:t>34.4?'joy':'wow',mouth:0,aL:[-215,-340+S(t,2.6,50)],rL:-.3,tilt:-.1+S(t,1.6,.08)})});
 g.fillStyle=lg(0,0,0,560,'rgba(7,20,38,.85)','rgba(7,20,38,0)');g.fillRect(0,0,W,560);
 const q=back(p(a,.25,.6));if(t<34.4)at(600,275,q,S(t,.6,.008),()=>{fitText('మీ ఉద్యోగాన్ని',0,-58,120,780,'#fff');fitText('AI చేయగలదా?',0,76,132,780,GOLD)});
 else{const e=back(p(t,34.4,34.75));at(600,270,e,S(t,1.2,.015),()=>{bubble(0,0,760,210,-1);fitText('కామెంట్‌లో చెప్పండి!',0,4,104,690,'#0a5f9c','Rama',.05,'#fff')})}},
// 14 branding
t=>{const a=t-35.7;cam(1+.02*a,540,960,0,()=>{rays(540,760,20,'#071426','#0b2444',t*.16);glow(540,720,820,'rgba(0,150,255,.5)');dust(t,60);
  const l=back(p(a,0,.45));at(540,660,l,0,()=>{ring(0,0,306+S(t,1,8),.9,'0,191,255',12);g.save();g.beginPath();g.arc(0,0,290,0,TAU);g.clip();g.drawImage(IM.profile,-290,-290,580,580);g.restore()});burst(540,660,p(a,.1,1),26,720);
  at(540,1090,back(p(a,.3,.65)),0,()=>{fitText('మీకు తెలుసా',0,0,170,900,GOLD)});at(540,1215,out(p(a,.5,.8)),0,()=>text(HANDLE,0,0,54,BLUE,'Int',.1));
  [['follow',235],['share',523],['subscribe',842]].forEach(([n,x],i)=>{const u=back(p(a,.75+i*.16,1.1+i*.16)),im=IM[n];at(x,1345,u*1.18*(1+.05*Math.max(0,S(t,1.3,1,-i*1.2))),0,()=>g.drawImage(im,-im.width/2,-im.height/2))});
  const r=back(p(a,.5,1));puppet('joy',270,mix(2700,1905,r),480,{r:S(t,1.6,.05),sy:1+.03*S(t,3.2)});robot(790,mix(2700,1880,r),{t,s:.66,mood:'joy',aL:[-230,-400+S(t,2.4,60)],rL:-.2,aR:[230,-400-S(t,2.4,60)],rR:.2,tilt:S(t,1.6,.1),mouth:.5})})}];
function tool(n,t){g.lineCap='round';if(n=='sickle'){g.beginPath();g.arc(6,-10,58,-2.6,.9);g.lineWidth=30;g.strokeStyle=INK;g.stroke();g.lineWidth=15;g.strokeStyle='#dfe7ee';g.stroke();at(44,40,1,.75,()=>box(-12,0,24,62,8,'#8a5226',7))}
 if(n=='drone'){for(const k of[-1,1]){box(k*50-26,-22,52,14,6,'#31445a',6);at(k*72,-44,[Math.abs(Math.cos(t*40))*.8+.2,1],0,()=>el(0,0,46,8,'#9fb4c6',5));box(k*72-5,-44,10,26,3,'#31445a',5)}box(-38,-34,76,50,20,'#ff9d2e',8);el(0,26,16,16,'#0b3b63',7);for(let i=0;i<5;i++){const u=((t*2+i*.2)%1);el(-40+i*20,44+u*48,4,8,`rgba(0,110,190,${1-u})`,0)}}
 if(n=='board'){box(-80,-58,160,106,8,'#1f5a43',10,'#8a5226');g.strokeStyle='#fff';g.lineWidth=7;for(let i=0;i<3;i++){g.beginPath();g.moveTo(-55,-30+i*26);g.lineTo(30-i*18,-30+i*26);g.stroke()}box(30,52,40,12,4,'#fff',4)}
 if(n=='tablet'){box(-62,-84,124,168,18,'#14263f',9);box(-48,-68,96,136,8,'#8fe6ff',0);star(0,-22,34,'#fff',t);box(-34,24,68,10,5,'#0077bb',0);box(-34,44,44,10,5,'#0077bb',0)}
 if(n=='pen'){at(0,0,1,.7,()=>{box(-16,-84,32,120,8,'#c7372f',8);g.beginPath();g.moveTo(-16,36);g.lineTo(16,36);g.lineTo(0,80);g.closePath();fs('#ffe2ad',7)})}
 if(n=='bot')robot(0,98,{t,s:.3,legs:0,mood:'joy',aL:[-230,-360+S(t,3,50)]})}
function icon(n){g.lineCap='round';if(n=='gear'){for(let i=0;i<8;i++)at(0,0,1,i*TAU/8,()=>box(-9,-50,18,24,4,'#31445a',0));el(0,0,35,35,'#31445a',0);el(0,0,14,14,'#fff',0)}
 if(n=='bulb'){el(0,-10,32,32,GOLD,7);box(-14,22,28,24,6,'#8fa3b4',6)}
 if(n=='chart'){[20,38,58].forEach((h,i)=>box(-38+i*28,34-h,20,h,4,'#0b7a4a',0));g.beginPath();g.moveTo(-38,-4);g.lineTo(-6,-22);g.lineTo(36,-46);g.lineWidth=8;g.strokeStyle='#0b4a8f';g.stroke()}
 if(n=='heart'){g.beginPath();g.moveTo(0,38);g.bezierCurveTo(-70,-10,-34,-56,0,-20);g.bezierCurveTo(34,-56,70,-10,0,38);fs('#d5283a',6)}
 if(n=='star')star(0,0,52,'#0b4a8f',.4);if(n=='note'){box(-32,-42,64,84,6,'#fff',7);box(-20,-24,40,8,4,'#7b4fc0',0);box(-20,-4,40,8,4,'#7b4fc0',0);box(-20,16,26,8,4,'#7b4fc0',0)}}
let LATER={13:12.15,14:12.15,17:19.75,18:19.75}; // shots made for the first, shorter cut keep their own clock
function scene(i,t){g.save();g.globalAlpha=1;SC[i](t-(LATER[i]||0));g.restore()}
const D=.15;
function picture(t){let i=CUTS.findIndex((c,k)=>t<CUTS[k+1]);if(i<0)i=SC.length-1;
 const nx=i+1<SC.length&&CUTS[i+1]-t<D?i+1:-1,pv=i>0&&t-CUTS[i]<D?i:-1,c=nx>0?nx:pv;if(c<0)return scene(i,t);
 const a=c-1,b=c,u=io(cl((t-CUTS[c]+D)/(2*D))),k=TR[c];
 if(k.startsWith('push')){const up=k=='pushup',L=up?H:W;g.save();g.translate(up?0:-u*L,up?-u*L:0);g.beginPath();g.rect(0,0,W,H);g.clip();scene(a,t);g.restore();g.save();g.translate(up?0:L-u*L,up?L-u*L:0);g.beginPath();g.rect(0,0,W,H);g.clip();scene(b,t);g.restore();
  g.fillStyle=`rgba(255,255,255,${.16*Math.sin(u*Math.PI)})`;for(let q=0;q<26;q++){up?g.fillRect(rnd(q)*W,rnd(q+5)*H-300,7,600):g.fillRect(rnd(q)*W-300,rnd(q+5)*H,600,7)}}
 else if(k=='iris'){scene(a,t);g.save();g.beginPath();g.arc(540,860,u*1350,0,TAU);g.save();g.clip();scene(b,t);g.restore();g.lineWidth=34;g.strokeStyle=GOLD;g.stroke();g.restore()}
 else{g.save();g.translate(540,860);const z=u<.5?1+u*.7:1.35-(u-.5)*.7;g.scale(z,z);g.translate(-540,-860);scene(u<.5?a:b,t);g.restore();g.fillStyle=`rgba(255,248,225,${.85*Math.pow(Math.sin(u*Math.PI),2)})`;g.fillRect(0,0,W,H)}}
let CAP=[],HANDLE='';
function caption(t){const c=CAP.find(c=>t>=c.a&&t<c.b);if(!c)return;const e=out(p(t,c.a,c.a+.14)),n=c.w.length;let sz=88;g.font=`700 ${sz}px Noto,Int`;const sp=()=>g.measureText(' ').width;let w=c.w.map(x=>g.measureText(x).width),tot=w.reduce((a,b)=>a+b,0)+sp()*(n-1);if(tot>940){sz*=940/tot;g.font=`700 ${sz}px Noto,Int`;w=c.w.map(x=>g.measureText(x).width);tot=w.reduce((a,b)=>a+b,0)+sp()*(n-1)}
 const s=sp();at(540,1452+18*(1-e),.9+.1*e,0,()=>{g.globalAlpha=e;let x=-tot/2;const k=c.t.filter(q=>t>=q-.03).length-1;c.w.forEach((q,i)=>{const on=i==k,u=on?out(p(t,c.t[i]-.03,c.t[i]+.09)):0;at(x+w[i]/2,-6*u,1+.07*u,0,()=>text(q,0,0,sz,on?GOLD:'#fff','Noto',.11));x+=w[i]+s})})}
function title(t){const o=1-p(t,2.25,2.5);if(o<=0)return;g.save();g.globalAlpha=o;g.fillStyle=lg(0,0,0,640,'rgba(7,20,38,.92)','rgba(7,20,38,.75)','rgba(7,20,38,0)');g.fillRect(0,0,W,640);at(610,300,back(p(t,.05,.35)),0,()=>{fitText(TITLE[0],0,-62,120,800,'#fff');fitText(TITLE[1],0,76,140,800,GOLD)});g.restore()}
function frame(t){g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,W,H);picture(t);
 if(t<CUTS[CUTS.length-2]-.1){g.globalAlpha=.6;g.drawImage(IM.watermark,56,176,205,184);g.globalAlpha=1}title(t);caption(t)}
function thumb(){g.setTransform(1,0,0,1,0,0);const t=1.4;rays(540,760,18,'#0a2348','#14508a',.1);glow(700,640,900,'rgba(0,170,255,.55)');robot(765,1270,{t:1.15,s:1.28,legs:0,mood:'sly',look:[-.7,.1],mouth:0,aL:[-205,-210],aR:[185,-330],cup:1,oR:0,tilt:.06});puppet('shock',330,1420,1010,{r:-.04});g.shadowColor=BLUE;g.shadowBlur=40;at(880,330,1,.1,()=>text('AI',0,0,210,'#dff8ff','Int',.09,'#0077bb'));g.shadowBlur=0}
async function init(){const im='bed vault desk street lens father mother me boss'.split(' ').map(n=>load(n,`/img/${n}.jpg`)),pn='shock worry learn joy whisper idea x7 bosscut'.split(' ').map(n=>load(n,`/img/${n}.png`));
 await Promise.all([...im,...pn,load('watermark','/brand/watermark.png'),load('profile','/brand/profile.png'),...['follow','share','subscribe'].map(n=>load(n,`/brand/end-${n}.png`)),...Array.from({length:162},(_,i)=>load('e'+(i+1),`/end/${String(i+1).padStart(3,'0')}.jpg`))]);
 await Promise.all(MORE.map(n=>load(n.split('.')[0],'/img/'+n)));
 await Promise.all([document.fonts.load('90px Rama','తె'),document.fonts.load('700 90px Noto','తె'),document.fonts.load('90px Int','A')]);{const q=await(await fetch('/data/timeline.json')).json();CAP=q.captions;HANDLE=q.handle}return true}
window.addEventListener('load',()=>{window.ready=init()});
