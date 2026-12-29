// SPDX-License-Identifier: GPL-3.0-or-later
// Escapement: independent moving-hour sector watch face concept, SVG renderer.
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include "type.h"

constexpr double PI=3.14159265358979323846;
struct P { double x,y; };
static const P pivot{240,253};
static double rad(double a){return a*PI/180.;}
static P polar(P c,double a,double r){return {c.x+r*std::sin(rad(a)),c.y-r*std::cos(rad(a))};}
static std::string n(double v,int p=4){std::ostringstream s;s<<std::fixed<<std::setprecision(p)<<v;return s.str();}
static std::ostream& o=std::cout;
// Color roles are distinct, rather than changing the entire black substrate.
struct Theme {
 const char *ink,*sage,*onSage,*scale,*track,*subtle,*surface;
};
static constexpr Theme palettes[]={
 {"#EFF1E8","#B4CEAD","#172118","#9BA9AF","#39454A","#66747A","#121A15"},
 {"#F0F2F5","#B9CEE0","#182631","#9AA9B9","#394650","#687687","#111820"},
 {"#F1F1F1","#C6C6C6","#202020","#A4A4A4","#444444","#717171","#161616"}
};
struct Opt {int h=10,m=9,s=34,date=24,theme=0,size=2400;bool aod=false;};
static void line(P a,P b,double w,std::string_view col,double alpha=1){
 o<<"<line x1=\""<<n(a.x)<<"\" y1=\""<<n(a.y)<<"\" x2=\""<<n(b.x)<<"\" y2=\""<<n(b.y)<<"\" stroke=\""<<col<<"\" stroke-width=\""<<n(w)<<"\" stroke-linecap=\"round\" opacity=\""<<n(alpha)<<"\"/>";
}
static void circle(P p,double r,std::string_view fill,std::string_view stroke="none",double sw=0,double alpha=1){
 o<<"<circle cx=\""<<n(p.x)<<"\" cy=\""<<n(p.y)<<"\" r=\""<<n(r)<<"\" fill=\""<<fill<<"\" stroke=\""<<stroke<<"\" stroke-width=\""<<n(sw)<<"\" opacity=\""<<n(alpha)<<"\"/>";
}
static void path(std::string_view d,std::string_view fill,std::string_view stroke="none",double sw=0,double alpha=1){
 o<<"<path d=\""<<d<<"\" fill=\""<<fill<<"\" stroke=\""<<stroke<<"\" stroke-width=\""<<n(sw)<<"\" stroke-linejoin=\"round\" stroke-linecap=\"round\" opacity=\""<<n(alpha)<<"\"/>";
}
static void arc(P c,double a,double b,double r,double w,std::string_view ink,double alpha=1){
 if(std::abs(b-a)<.001)return;
 P x=polar(c,a,r),y=polar(c,b,r);std::ostringstream d;
 d<<"M"<<n(x.x)<<" "<<n(x.y)<<" A"<<n(r)<<" "<<n(r)<<" 0 "<<(std::abs(b-a)>180?1:0)<<" "<<(b>a?1:0)<<" "<<n(y.x)<<" "<<n(y.y); path(d.str(),"none",ink,w,alpha);
}
template<size_t N> static const Glyph& find(const Glyph (&font)[N],char c){
 for(const auto&g:font)if(g.ch==c)return g;
 throw std::runtime_error("Unsupported glyph");
}
template<size_t N> static void word(const Glyph (&font)[N],std::string_view text,P p,double cap,std::string_view color,double spacing=0,double maxWidth=500){
 double left=1e9,right=-1e9,at=0,bottom=1e9,top=-1e9;
 for(char c:text){if(c==' '){at+=470+spacing;continue;}const auto&g=find(font,c);left=std::min(left,at+g.l);right=std::max(right,at+g.r);bottom=std::min(bottom,g.b);top=std::max(top,g.t);at+=g.adv+spacing;}
 if(right<left)return;
 // Bound by measured ink width as well as the cap height. Hour pairs
 // like 00 and 23 cannot overflow their travelling lens at oblique angles.
 const double scale=std::min({cap/find(font,'H').t,maxWidth/std::max(1.,right-left),(cap+3.0)/std::max(1.,top-bottom)});
 const double tx=p.x-scale*(left+right)*.5,ty=p.y+scale*(top+bottom)*.5;
 o<<"<g transform=\"translate("<<n(tx)<<" "<<n(ty)<<") scale("<<n(scale,7)<<" "<<n(-scale,7)<<")\" fill=\""<<color<<"\">";at=0;
 for(char c:text){if(c==' '){at+=470+spacing;continue;}const auto&g=find(font,c);o<<"<path transform=\"translate("<<n(at)<<" 0)\" d=\""<<g.path<<"\"/>";at+=g.adv+spacing;}
 o<<"</g>";
}
static std::string two(int v){return (v<10?"0":"")+std::to_string(v);}
static double minAngle(const Opt&s){return -90+3.0*(s.m+s.s/60.0);}



// One axis and three radii define the entire mechanism. There are no
// arbitrary blobs, asymmetric housing profiles or free-floating cards.
constexpr double carrierR=124.0, carrierSize=42.0;
constexpr double railR=149.0,tickR=179.0,labelR=198.5;
static void base(const Opt&s,const Theme&t){
 circle({240,240},240,"#000000");
 const double a=minAngle(s);
 arc(pivot,-90,90,railR,s.aod?1.5:2.5,t.track);
 if(a>-90)arc(pivot,-90,a,railR,s.aod?1.6:3.2,t.sage,s.aod?.58:.9);
 for(int i=0;i<=60;i++){
  const double ang=-90+i*3.;
  bool major=i%10==0,mid=i%5==0;
  if(s.aod&&!mid)continue;
  const double inner=tickR-(major?14.0:mid?9.5:5.5);
  line(polar(pivot,ang,inner),polar(pivot,ang,tickR),major?3.3:mid?2.2:1.5,
       major?t.ink:mid?t.scale:t.subtle,s.aod?(major?.84:.70):1);
  if(major)word(small,two(i),polar(pivot,ang,labelR),17.0,s.aod?t.scale:t.ink,-28,30);
 }
}
static void lower(const Opt&s,const Theme&t){
 // Main time is always one full, optically centered horizontal unit. Both
 // digit pairs share a baseline and measured width bounds.
 const std::string time=two(s.h)+":"+two(s.m);
 word(dial,time,{240,344},73.0,t.ink,-64,330);
 word(small,"DATE "+two(s.date),{240,405},13.0,t.scale,65,155);
 if(!s.aod){
  // Tiny centered lower seconds scale, deliberately subordinate. The
  // moving indicator is round and geometry aligned with twelve intervals.
  constexpr double x0=161,x1=319,y=429;
  const double x=x0+(x1-x0)*s.s/60.;
  for(int i=0;i<=12;i++){
   const double px=x0+(x1-x0)*i/12.;
   const bool major=i%3==0;
   line({px,y-(major?4:2)},{px,y+(major?4:2)},major?2.1:1.3,t.scale,major?.78:.52);
  }
  // A clear but small circle marks seconds, separate from the hour carriage.
  circle({x,y},4.4,"#000000",t.sage,1.6);
 }
}
static void carrier(const Opt&s,const Theme&t){
 const double a=minAngle(s);
 const P c=polar(pivot,a,carrierR);
 // Simple concentric pivot + one straight structural line. Every element
 // is either circular, straight or part of the actual calibrated arc.
 const double inner=carrierR-carrierSize-2;
 line(polar(pivot,a,11),polar(pivot,a,inner),s.aod?1.8:2.6,t.track);
 circle(pivot,10.0,"#000000",t.scale,s.aod?1.4:2.2);
 circle(pivot,3.3,t.sage);
 // Separate short pointer, not an organic protrusion from the circle.
 line(polar(pivot,a,carrierR+carrierSize+3.5),polar(pivot,a,tickR),s.aod?2.1:3.1,t.sage);
 if(s.aod){
  circle(c,carrierSize,"#000000",t.sage,1.8);
  word(dial,two(s.h),c,43.5,t.sage,-56,63);
 }else{
  // A perfectly circular low-chroma enamel-like carriage with restrained
  // contrast, no gradient and no fluorescent color.
  circle(c,carrierSize+2.0,"#000000");
  circle(c,carrierSize,t.sage);
  word(dial,two(s.h),c,43.5,t.onSage,-56,63);
 }
}

static int integer(const std::string&v){size_t used=0;int x=std::stoi(v,&used);if(used!=v.size())throw std::runtime_error("Invalid integer");return x;}
static Opt parse(int argc,char**argv){
 Opt s;for(int i=1;i<argc;i++){
  std::string a=argv[i];auto req=[&]{if(++i>=argc)throw std::runtime_error("Missing "+a);return std::string(argv[i]);};
  if(a=="--time"){auto v=req();if(v.size()!=8||v[2]!=':'||v[5]!=':')throw std::runtime_error("Use HH:MM:SS");for(size_t j:{0,1,3,4,6,7})if(v[j]<'0'||v[j]>'9')throw std::runtime_error("Use HH:MM:SS");
   s.h=integer(v.substr(0,2));s.m=integer(v.substr(3,2));s.s=integer(v.substr(6,2));}
  else if(a=="--date")s.date=integer(req());else if(a=="--size")s.size=integer(req());else if(a=="--palette")s.theme=integer(req());else if(a=="--aod")s.aod=true;else throw std::runtime_error("Unknown argument "+a);
 }
 if(s.h<0||s.h>23||s.m<0||s.m>59||s.s<0||s.s>59||s.date<1||s.date>31||s.size<128||s.size>8000||s.theme<0||s.theme>2)throw std::runtime_error("Out of range");
 if(s.aod)s.s=0;
 return s;
}
int main(int argc,char**argv){
 try{const auto s=parse(argc,argv);const auto&t=palettes[s.theme];
 o<<"<svg xmlns=\"http://www.w3.org/2000/svg\" width=\""<<s.size<<"\" height=\""<<s.size<<"\" viewBox=\"0 0 480 480\"><defs><clipPath id=\"round\"><circle cx=\"240\" cy=\"240\" r=\"240\"/></clipPath></defs><g clip-path=\"url(#round)\">";
 base(s,t);lower(s,t);carrier(s,t);o<<"</g></svg>\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
