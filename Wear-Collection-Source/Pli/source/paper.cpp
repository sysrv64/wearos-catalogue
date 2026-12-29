#include <cmath>
#include <cstdio>
#include <algorithm>
#include <cstdlib>
#include <vector>
using namespace std;
constexpr float tau=M_PI*2;
using u8=unsigned char;
float sat(float x){return min(1.f,max(x,0.f));}
struct V{float r,g,b;
 V operator+(V v)const{return {r+v.r,g+v.g,b+v.b};}
 V operator*(float k)const{return {r*k,g*k,b*k};}
};
V operator*(float k,V v){return v*k;}
V mix(V a,V b,float t){return a*(1-t)+b*t;}
float fract(float x){return x-floor(x);}
float randf(unsigned x){x ^= x >> 16; x *= 0x7feb352d; x^=x>>15; x*=0x846ca68b; x^=x>>16;return x*4.656612873e-10f-1;}
float noise(float x,float y){
 int ix=(int)floor(x),iy=(int)floor(y);
 float a=fract(x),b=fract(y);
 unsigned i=ix+iy*8927;
 return (1-b)*((1-a)*randf(i)+a*randf(i+1))+b*((1-a)*randf(i+8927)+a*randf(i+8928));
}
float square(float x){return x*x;}
struct Surface {float r,a,co,si,x,y,grain;};
int main(int argc,char**argv){
 int n=atoi(argv[1]),style=atoi(argv[2]);float R=atof(argv[3]),end=atof(argv[4]);
 vector<Surface> surf(n*n);
 float px=480.f/n;
 #pragma omp parallel for
 for(int y=0;y<n;y++)for(int x=0;x<n;x++){
  float u=(x+.5f)*px-240,v=(y+.5f)*px-240,r=hypot(u,v);
  auto &q=surf[y*n+x];
  q.r=r;q.x=u;q.y=v;q.a=fract(atan2(u,-v)/tau)*60;q.co=u/r;q.si=v/r;
  q.grain=randf(y*n+x)*4.2f+1.85f*noise(u*2,v*2)+1.f*noise(u*.75f,v*.75f)+.8f*noise(u*.19f,v*.25f);
 }
 vector<u8> overlay(n*n*4),out(n*n*4);float now,endmark;
 while(fread(&now,sizeof(float),1,stdin)==1&&fread(&endmark,sizeof(float),1,stdin)==1&&fread(overlay.data(),1,overlay.size(),stdin)==overlay.size()){
 #pragma omp parallel for
 for(int i=0;i<n*n;i++){
  const auto& q=surf[i];float x=q.x,y=q.y,r=q.r,a=q.a,grain=q.grain;
  int k=i*4;
  float alpha=sat((240-r)/px+.5f);
  if(alpha==0){out[k+3]=0;continue;}
  V color={246,242,231};
  const float d=r-R;
  const float light=-(x*.52f+y*.85f)/240;
  const V plate=V{247,244,235}*(.995f+.027f*light-.009f*square(r/200))+V{1,1,1}*grain*.97f;
  if(d>=-px){
   float f=fract(a);
   float facet=abs(2*f-1);
   float sun=(q.si*.55f-q.co*.83f);
   float facing=(f<.5?-1.f:1.f);
   float val=(style==0?.80f:style==1?.71f:.83f)+facing*(.055f*sun+.081f)+(.15f-.018f*sun)*facet+.044f*light;
   val-=.115f*exp(-facet*17);
   val+=.046f*exp(-(1-facet)*24);
   float z=1.f;
   float pos=fract((a-now)/60.f)*60.f;
   bool selected=pos<endmark-now;
   if(style==1)val+=.13f*(.5-f);
   V crease=V{239,235,222}*val;
   if(selected){
    float l=sat((val-.5f)/.59f);
    crease=V{148+119*l,20+71*l*l,6+37*l*l};
    if(style==2)crease=V{139+115*l,24+70*l,9+32*l};
   }
   float pen=.61f+q.si*.33f+q.co*.19f;
   float depth=max(0.f,d);
   float shade=1-.095f*exp(-depth/14.f)-(.033f+.37f*pen)*exp(-depth/(2+pen*6))-.27f*exp(-depth/.88f);
   crease=crease*shade+V{1,1,1}*grain*.87;
   color=mix(plate,crease,sat(.5f+d/px));
  }else{
   color=plate;
   if(d>-1)color=color*(1+.078f*light*(1+d));
  }
  float mask=overlay[k+3]/255.f;
  auto blend=[&](int g,float paper){out[k+g]=roundf(clamp(paper*(1-mask)+overlay[k+g]*(1.f+.002f*grain),0.f,255.f));};
  blend(0,color.r);blend(1,color.g);blend(2,color.b);out[k+3]=roundf(255*alpha);
 }
 fwrite(out.data(),1,out.size(),stdout);
 }
}
