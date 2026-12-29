#include <cmath>
#include <cstdio>
#include <vector>
#include <algorithm>
#include <random>
using namespace std;
constexpr double pi=M_PI;
double root(int m,int n){
 double a=0.1,b=.2;
 for(;;b+=.24){
 if(jn(m,a)*jn(m,b)<0&&!--n)break;
 a=b;
 }
 for(int i=0;i<45;i++){double c=(a+b)/2;if(jn(m,a)*jn(m,c)>0)a=c;else b=c;}
 return .5*(a+b);
}
struct Mode{
 int m,n;
 float table[4097];
 Mode(int a,int b):m(a),n(b){
 const double w=root(a,b);
 for(int j=0;j<=4096;j++)table[j]=jn(m,w*j/4096.);
 }
 float eval(float r,float t,float angle=0){
 float x=clamp(r*4096.f,0.f,4095.999f);int i=x;
 return (table[i]+(table[i+1]-table[i])*(x-i))*cosf(m*(t-angle));
 }
};
