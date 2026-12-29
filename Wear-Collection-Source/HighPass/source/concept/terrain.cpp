// High Pass. Procedural alpine relief, integrated dial finish and skyline.
// Orthographic projection along z. The horizontal unit is one dial point.
// The local y axis points down. Raw sRGB stream goes to stdout.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
using namespace std;
constexpr int S=5,N=480*S;
struct Color {
 double r,g,b;
 Color operator*(double a)const{return {r*a,g*a,b*a};}
 Color operator+(Color a)const{return {r+a.r,g+a.g,b+a.b};}
};
double sat(double a){return clamp(a,0.,1.);}
double smooth(double a,double b,double x){
 double f=sat((x-a)/(b-a));return f*f*(3-2*f);
}
Color mix(Color a,Color b,double f){return a*(1-f)+b*f;}
double grainHash(int x,int y){
 uint32_t a=x*283923481u+y*129326297u+1242391;
 a=(a^(a>>16))*0x7feb352du;a=(a^(a>>15))*0x846ca68bu;
 return (a^(a>>16))*(2./4294967295.)-1;
}
double noise(double x,double y){
 int i=floor(x),j=floor(y);
 double f=smooth(0,1,x-i),g=smooth(0,1,y-j);
 return ((1-f)*grainHash(i,j)+f*grainHash(i+1,j))*(1-g)+g*((1-f)*grainHash(i,j+1)+f*grainHash(i+1,j+1));
}
double rock(double x,double z,int oct=8){
 double out=0,amp=1;
 for(int i=0;i<oct;i++){
  double n=noise(x,z);out+=(.26-abs(n))*amp;
  double t=x;x=1.86*x+.972*z+3.2;z=-.972*t+1.86*z+5.7;amp*=.51;
 }
 return out;
}
struct Peak{double x,y,k;};
constexpr Peak peaks[]={{0,258,.58},{67,282,.52},{112,242,.99},{139,249,.8},{176,208,1.1},{205,208,1.18},{240,158,1.26},{284,214,1.04},{317,225,.92},{347,256,.81},{400,271,.75},{464,226,.79}};
double elev(double x,double z){
 double u=x+z*.14+z*.20*sin(x*.075+z*.016)+min(z,34.)*.28*noise(.033*x,z*.015);
 double y=520;
 for(auto p:peaks){
  double d=abs(u-p.x);
  y=min(y,p.y+p.k*d*(1-.0015*min(d,152.))+.17*z);
 }
 double arch=(z*.99+158+abs((x-240)+z*.29)*1.47);
 y=min(y+.89*z,arch);
 y+=rock(x*.037-z*.009,z*.013)*min(24.,12+z*.23);
 y+=5*rock(x*.14+z*.018,z*.044,5);
 y+=1.5*rock(.5*x,.32*z,4);
 return y;
}
Color img[N][N];
int sky[N];
void base(){
 for(int i=0;i<N;i++){
  double x=(i+.5)/S;
  sky[i]=N;
  for(int j=0;j<N;j++){
   double y=(j+.5)/S,r=hypot(x-240,y-240),a=atan2(y-240,x-240);
   double f=smooth(22,300,y+28*sin(a*2-.3));
   double ray=cos(2*a+1.1)*.5+.5,grain=grainHash(i,j);
   Color c=mix({6,11,13},{74,104,96},pow(f,1.7))+Color{13,16,15}*pow(ray,3.);
   c=c+Color{4,4,4}*(grain+noise(a*580,1)+noise(a*278,2));
   for(int k=0;k<3;k++){
    double b=227+k*32+noise(x*.019,k*2+29)*28+rock(x*.026,k*19-11)*23;
    if(y>b)c=mix(Color{30.,49.,49.}*(1.-k*.29),Color{102,142,133},.24*smooth(0,43,y-b));
   }
   c=c*(1-.56*smooth(156,214,r));
   img[j][i]=c;
  }
 }
}
void relief(){
 vector<double> prev(N),row(N);
 for(int iz=-1;iz<=S*222;iz++){
  double z=iz/double(S),wall=1e6;
  for(int i=0;i<N;i++)row[i]=elev((i+.5)/S,z);
  if(iz>=0)for(int i=1;i<N-1;i++){
   double x=(i+.5)/S,y=row[i];
   wall=min(y,wall+.62/S);
   int a=clamp(int(prev[i]*S),0,N-1),b=clamp(int(y*S),0,N-1);
   sky[i]=min(sky[i],b);
   if(b<a||b>414*S)continue;
   double dx=(row[i+1]-row[i-1])*S*.5,dz=(row[i]-prev[i])*S;
   double d=sqrt(1+dx*dx+dz*dz),f=sat((.92-.99*dx+.22*dz)/d*.76);
   double shadow=1-smooth(.15,1.7,y-wall);
   double snow=sat(.83+.46*noise(x*.052,z*.13)+.37*noise(x*.19,z*.14)+.3*noise(x*1.1,z*.9)-(y-161)*.0037-(d-1)*.26);
   double light=pow(f,1.4)*(.23+.77*shadow);
   Color ice=mix(Color{42,65,73},Color{245,247,237},light);
   Color stone=mix(Color{9,18,23},Color{147,162,151},light);
   Color c=mix(stone,ice,smooth(.15,.66,snow));
   c=c+Color{8,13,14}*(sat(dz*.48)*(.5+noise(x*.06,z*.03)*.45));
   double fade=(1-.96*smooth(223,375,y))*(1-.72*smooth(150,211,hypot(x-240,y-240)));
   c=mix({5,11,13},c,fade);
   for(int j=a;j<=b;j++)img[j][i]=c;
  }
  row.swap(prev);
 }
}
int main(){
 base();relief();
 FILE* route=fopen("route.json","w");
 fputc('[',route);
 for(int i=74;i<=406;i++){
  double w=0,v=0;
  for(int k=-52;k<=52;k++){
   double a=exp(-.5*k*k/238.);
   w+=a;v+=a*sky[i*S+k]/S;
  }
  fprintf(route,"%s%.2f",i==74?"":",",v/w-5);
 }
 fprintf(route,"]\n");fclose(route);
 for(int j=0;j<N;j++)for(int i=0;i<N;i++){
  Color c=img[j][i];double x=(i+.5)/S,y=(j+.5)/S,r=hypot(x-240,y-240);
  if(y>330)c=mix(c,{5,10,12},smooth(330,380,y));
  if(r>209)c={0,0,0};
  for(double v:{c.r,c.g,c.b})putchar(clamp(int(v+.5),0,255));
 }
}
