// Orthographic ray integration of a density field, lit from the top left.
// g++ -std=c++17 -O3 -fopenmp vapor.cpp -o vapor
// ./vapor 5 | magick -size 900x480 -depth 8 rgba:- cloud.png
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <random>
using namespace std;
float grid[128*128*128];
inline float sample(int x,int y,int z){
 return grid[((z&127)<<14)+((y&127)<<7)+(x&127)];
}
inline float mix(float a,float b,float t){return a+(b-a)*t;}
inline float ease(float t){return t*t*(3-2*t);}
float noise(float x,float y,float z){
 int a=floorf(x),b=floorf(y),c=floorf(z);
 float u=ease(x-a),v=ease(y-b),w=ease(z-c);
 auto slice=[&](int k){return mix(mix(sample(a,b,k),sample(a+1,b,k),u),mix(sample(a,b+1,k),sample(a+1,b+1,k),u),v);};
 return mix(slice(c),slice(c+1),w);
}
struct Puff{float x,y,z,r;};
Puff p[]={{43,59,4,16},{57,52,1,22},{75,41,7,24},{93,40,1,28},{115,48,6,22},{128,57,-3,17},{147,62,3,10},{31,62,0,10},{65,61,-15,13},{104,58,-13,17},{81,53,-16,17},{122,62,-8,12},{98,29,-6,15}};
inline float density(float x,float y,float z,int oct=6){
 float d=2000;
 for(auto s:p){
  float X=x-s.x,Y=y-s.y,Z=z-s.z;
  d=min(d,(X*X+Y*Y+Z*Z-s.r*s.r)/s.r);
 }
 d=max(d,2*(y-72));
 if(d>22)return 0;
 if(d<-23)return 1;
 d*=.5f;
 float f=.082f;
 for(int i=0;i<oct;i++){
  d+=noise(x*f+9.2f,y*f,z*f)*(.55f/f);
  f*=2.09f;
 }
 return clamp((2.5f-d)*.28f,0.f,1.f);
}
int main(int argc,char**argv){
 mt19937 g(421);
 for(auto&v:grid)v=float(g())/2147483648.f-1;
 int k=argc>1?atoi(argv[1]):5,w=180*k,h=96*k;
 vector<unsigned char> data(w*h*4);
 #pragma omp parallel for schedule(dynamic, 1)
 for(int j=0;j<h;j++)for(int i=0;i<w;i++){
  float x=float(i)/k,y=float(j)/k,op=0,l=0,rim=0;
  float jitter=fmodf((i*0.75487766f+j*0.56984f),1.f);
  for(float z=-42+jitter*.63f;z<40&&op<.998f;z+=.63f){
   float den=density(x,y,z);
   if(den<=0)continue;
   float depth=0;
   for(float t=1;t<56;t*=1.83f)
    depth+=density(x-.60f*t,y-.77f*t,z-.21f*t,t>7?3:5)*t*.12f;
   float wgt=(1-op)*den*.165f;
   l+=wgt*clamp((.14f+.82f*expf(-depth*.88f)+.21f*(1-y/72)),0.f,1.f);
   rim+=wgt*expf(-2*depth);
   op+=wgt;
  }
  if(op<.002f) continue;
  l/=op;rim/=op;
  int idx=(j*w+i)*4;
  data[idx]=min(255.f,122+153*l+14*rim);
  data[idx+1]=min(255.f,151+120*l);
  data[idx+2]=min(255.f,185+77*l-11*rim);
  data[idx+3]=roundf(255*op);
 }
 fwrite(data.data(),1,data.size(),stdout);
}
