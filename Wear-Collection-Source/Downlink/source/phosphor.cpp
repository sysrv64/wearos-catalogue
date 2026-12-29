#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
using namespace std;
using Byte=unsigned char;
int main(int argc,char** argv){
 const int n=atoi(argv[1]),v=atoi(argv[2]);
 const bool night=atoi(argv[3])!=0,screen=atoi(argv[4])!=0;
 const int scale=atoi(argv[5]);
 const int src=n*scale;
 vector<Byte> input(src*src*4),raw(n*n*4),out(n*n*4);
 vector<float> a(v*v*3),b(v*v*3),light(v*v*3);
 vector<float> scan(n);
 auto blur=[&](int radius,int passes,float weight){
   b=a;
   for(int rounds=0;rounds<passes*2;rounds++){
     for(int y=0;y<v;y++){
       float sums[3]={};
       float* row=&b[y*v*3];
       for(int x=0;x<radius;x++)for(int c=0;c<3;++c)sums[c]+=row[x*3+c];
       for(int x=0;x<v;x++){
         for(int c=0;c<3;c++){
            if(x+radius<v)sums[c]+=row[(x+radius)*3+c];
            if(x-radius>0)sums[c]-=row[(x-radius-1)*3+c];
            light[(x*v+y)*3+c]=sums[c]/float(2*radius+1);
         }
       }
     }
     light.swap(b);
   }
   for(int i=0;i<v*v*3;i++)light[i]=b[i]*weight;
 };
 auto mainlight=light;
 vector<int> lo(n);
 vector<float> alpha(n);
 for(int i=0;i<n;i++){
    float cur=clamp((i+.5f)*v/n-.5f,0.f,v-1.001f);
    lo[i]=int(cur);
    alpha[i]=cur-lo[i];
    double phase=(i+.5)*2*M_PI*240/n;
    scan[i]=night?1.:1.-.097*cos(phase)-.027*cos(2*phase);
 }
 while(fread(input.data(),1,input.size(),stdin)==input.size()){
   fill(a.begin(),a.end(),0);
   float res=(float)(v*v)/(n*n);
   for(int y=0;y<n;y++)for(int x=0;x<n;x++){
     int k=4*(y*n+x);
     int g=(y*v/n*v+x*v/n)*3;
     for(int c=0;c<4;c++){
       int t=0;
       for(int j=0;j<scale;j++)for(int i=0;i<scale;i++)t+=input[4*((y*scale+j)*src+x*scale+i)+c];
       int u=(t+scale*scale/2)/(scale*scale);
       raw[k+c]=u;
       if(c<3)a[g+c]+=res*u*(u/255.f);
     }
   }
   blur(2,2,.29f);
   light.swap(mainlight);
   blur(8,2,.195f);
   for(int i=0;i<v*v*3;i++)light[i]+=mainlight[i];
   for(int y=0;y<n;y++)for(int x=0;x<n;x++){
      int k=4*(y*n+x);
      float dx=alpha[x],dy=alpha[y];
      int g=3*(lo[y]*v+lo[x]);
      float d=raw[k+3]/255.f;
      for(int c=0;c<3;c++){
        float p=raw[k+c];
        float* q=&light[g+c];
        float z=((q[0]*(1-dx)+q[3]*dx)*(1-dy)+(q[v*3]*(1-dx)+q[v*3+3]*dx)*dy);
        if(night)z=0;
        float l=p*scan[y]+d*z*(1-.00363f*p);
        out[k+c]=clamp(int(l+.5),0,255);
      }
      out[k+3]=screen?255:raw[k+3];
   }
   fwrite(out.data(),1,out.size(),stdout);
 }
}
