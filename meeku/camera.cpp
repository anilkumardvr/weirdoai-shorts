#include<bits/stdc++.h>
using namespace std;
using B=unsigned char;
#ifndef WIDTH
#define WIDTH 1080
#define HEIGHT 1920
#endif
const int W=WIDTH,H=HEIGHT;
B bg[2][H][W][3],f[H][W][3];
double wrap(double v,double m){v=fmod(v,m);return v<0?v+m:v;}
double smooth(double t){t=clamp(t,0.,1.);return t*t*(3-2*t);}
void glow(double x,double y,double r,double power,double g=.69,double b=.18){
if(power<.002)return;
for(int j=max(0,int(y-2*r));j<=min(H-1,int(y+2*r));j++)
for(int i=max(0,int(x-2*r));i<=min(W-1,int(x+2*r));i++){
double d=((i-x)*(i-x)+(j-y)*(j-y))/(r*r);
double a=power*exp(-d*1.6);
auto p=f[j][i];p[0]+=min(255.-p[0],a*255);p[1]+=min(255.-p[1],a*255*g);p[2]+=min(255.-p[2],a*255*b);}
}
// Perspective particles with deterministic trajectories. Each process draws one shot.
int main(int argc,char** argv){
 if(argc<5) return 1;
 double closer=argc>5?atof(argv[5]):0;          // a second line on the same picture is seen from nearer
 int count=stoi(argv[1]),shot=stoi(argv[2]);
 string effect=argv[3];
 if(fread(bg[0],1,sizeof f,stdin)!=sizeof f)return 2;
 for(int n=0;n<count;n++){
  double t=n/30.,u=smooth(n/double(count-1));
  double z=1.015+closer+(shot%3==2?.22:.14)*(shot%2?u:1-u);
  double cx=shot%3==2?W*(.2407+.4815*u):W*.5,cy=shot%3==1?H*(.625-.2604*u):H*.474;
  #pragma omp parallel for num_threads(3)
  for(int j=0;j<H;j++){
   double y=cy+(j-cy)/z;int iy=y;double l=y-iy;
   for(int i=0;i<W;i++){
    double x=cx+(i-cx)/z;int ix=x;double m=x-ix;
    for(int a=0;a<3;a++){
     auto q=bg[0][iy][ix]+a;
     f[j][i][a]=(1-l)*((1-m)*q[0]+m*q[3])+l*((1-m)*q[3*W]+m*q[3*W+3]);
    }
   }
  }
  mt19937 gen(stoi(argv[4])+shot);
  auto rnd=[&](){return gen()/4294967296.;};
  bool rain=effect=="rain", swarm=effect=="swarm";
  for(int i=0;i<(rain?520:swarm?155:40);i++){
   double a=rnd()*6.283,depth=.5+rnd()*3;
   double x=rnd()*(W+320)-160,y=rnd()*(H+260)-130;
   if(rain){
    x=wrap(x+600-120*t/depth,W+320)-160;
    y=wrap(y+20+1500*t/depth,H+260)-130;
    for(int j=0;j<34/depth;j+=2)glow(x-j*.08,y+j,3/depth,.18,1.1,1.4);
    continue;
   }
   double p=pow(.5+.5*sin(a+t*(2+rnd()*3)),2),r=5/depth;
   x+=(42*t+78*sin(t+a))/depth;y-=(120*t+42*sin(a+3*t))/depth;
   if(swarm&&i<100){
    double s=u-i*.005;
    if(s<=0)continue;
    x=W*.5+320*sin(s*7)+sin(a)*s*230;y=H*(.7135-.5833*s)+110*sin(a+5*s);
    p=(.3+.7*p)*smooth(s*9);
   }
   if(effect=="mist"){glow(x,y,r*9,.042*p,.97,1.1);continue;}
   glow(x,y,10*r,.2*p);glow(x,y,r,1.8*p,.92,.5);
  }
  if(effect=="glow")glow(W*.5,H*.479,325,.095*(1+sin(4*t)));
  if(effect=="flight"){
   double x=W*.407+190*sin(u*7),y=H*(.6615-.4818*u);
   glow(x,y,108,.5);glow(x,y,17,2);
   for(int side:{-1,1})for(int j=1;j<34;j++)
    glow(x+side*j*(.6+.39*cos(41*t)),y-j,5,.12,.96,.56);
  }
  if(fwrite(f,1,sizeof f,stdout)!=sizeof f)return 3;
 }
}
