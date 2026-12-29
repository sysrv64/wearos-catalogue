#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdio>
#include <string>
using namespace std;
constexpr float tau=M_PI*2;
inline float sq(float x){return x*x;}
inline float sat(float x){return clamp(x,0.f,1.f);}
inline float smooth(float x){x=sat(x);return x*x*(3-2*x);}
inline float st(float a,float b,float x){return smooth((x-a)/(b-a));}
inline float mix(float x,float y,float a){return x+(y-x)*a;}
struct V{
    float x,y;
    V operator+(V p)const{return{x+p.x,y+p.y};}
    V operator-(V p)const{return{x-p.x,y-p.y};}
    V operator*(float a)const{return{x*a,y*a};}
    float dot(V p)const{return x*p.x+y*p.y;}
    float len()const{return sqrtf(dot(*this));}
    V right()const{return{-y,x};}
};
V at(float a){return {sinf(a),-cosf(a)};}
struct C{
    float r,g,b;
    C operator+(C x)const{return {r+x.r,g+x.g,b+x.b};}
    C operator*(float a)const{return {r*a,g*a,b*a};}
};
C mix(C x,C y,float a){return x*(1-a)+y*a;}
struct F{float d=-.4,h=0,shadow=0;};
int palette=0,layer=0,relative=0;
vector<unsigned char> marks;

// Coordinates range from -1 to +1. Each worker owns a frame buffer.
struct Paint{
    int n;
    float k;
    vector<F> f;
    vector<unsigned char> rgba;
    Paint(int N):n(N),k(2.f/n),f(n*n),rgba(n*n*4){}

    // Merge signed distances, heights and contact shadows over a bounded region.
    template<class T>void blob(V center,float R,float softness,T func){
        int x0=max(0,int((center.x+1-R)/k)),x1=min(n-1,int((center.x+1+R)/k)+1);
        int y0=max(0,int((center.y+1-R)/k)),y1=min(n-1,int((center.y+1+R)/k)+1);
        for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){
            V p={(i+.5f)*k-1,(j+.5f)*k-1};
            F &v=f[j*n+i];
            auto [d,r]=func(p-center);
            if(d<-.2f)continue;
            float h=d*(2*r-d);
            float u=sat(.5f+.5f*(d-v.d)/softness);
            v.d=mix(v.d,d,u)+softness*u*(1-u);
            float s2=softness*max(.055f,2*r);
            float w=v.h==0?1.f:sat(.5f+.5f*(h-v.h)/s2);
            v.h=mix(v.h,h,w)+s2*w*(1-w);
            v.shadow=max(v.shadow,sq(sat(1+d/(r*.42f+.004f))));
        }
    }
    void drop(V center,float R,float softness=.04f,float stretch=1.f,V axis={0,-1}){
        if(R<.0008f)return;
        blob(center,R*stretch*2+.035f,softness,[&](V p){
            float u=p.dot(axis),v=p.dot(axis.right());
            float r=R/sqrtf(stretch);
            return pair{r-sqrtf(sq(v)+sq(u/(stretch*sqrtf(stretch)))),r};
        });
    }

    // A rounded, tapered ridge. The end coordinate is the distance from the center.
    void hand(float a,float end,float start,float mid,float tip,float swell,float side=0){
        V dir=at(a),normal=dir.right();
        V center=dir*(end*.5f);
        blob(center,end*.5f+start*1.8f,.076f,[&](V off){
            float x=off.dot(dir)+end*.5f, y=off.dot(normal);
            float t=sat(x/end);
            float r=mix(start,mid,st(.04f,.72f,t));
            r=mix(r,tip,st(.72f,1.f,t));
            r+=swell*sinf(t*3.14159f);
            float v=y-side*sinf(t*3.14159f);
            return pair{r-sqrtf(sq(v)+sq(x-t*end)),r};
        });
    }
    void draw(float t,float aod=0){
        fill(f.begin(),f.end(),F{});
        float sec=60+t;
        if(sec>=60)sec-=60;
        float turn=st(.06f,.49f,t);
        if (t>.06f)turn+=.115f*st(.06f,.41f,t)*sinf((t-.2f)*10.f)*expf(-max(0.f,t-.42f)*7.f);
        float phase=t-floorf(t);
        float flow=phase-.65f*phase+.65f*st(.38f,.98f,phase);
        float spring=sinf((phase-.53f)*tau)*sq(sinf(phase*tau*.5f));
        float hour=0,minute=tau*relative/360.f;
        float bump=st(-.16f,.265f,t)*st(.85f,.265f,t);
        float R=.175f+.052f*bump+.004f*cosf(t*tau);
        if(layer==3)drop({0,0},R,.083f);
        if(layer>=4){float rr=layer==4?.0195f:layer==5?.032f:.052f;drop({0,0},rr,.026f,layer==6?1.18f:1.f, V{1,0});}
        if(layer==1||layer==3)hand(hour,.518,.112,.072,.066,-.005f+.004f*sinf(3*t));
        if(layer==2||layer==3)hand(minute,.765,.082,.032,.011,-.013f+.002f*cosf(t*5),-.012f*bump);
        if(layer==3)for(int j=0;j<16;j++){
            float a=tau*(j+.2f)/16.f+.034f*sinf(3.1f*t);
            V d=at(a);
            float x=sq(sq(.5f+.5f*cosf(a-(floorf(t)+flow)*tau/60)));
            float length=(.092f+.032f*cosf(1.71f*j+t*3.75f)+(.09f+.06f*spring)*x+.089f*bump);
            length*=st(.91f,.62f,cosf(a-hour))*st(.946f,.79f,cosf(a-minute));
            length*=1-aod*.43f;if(length<.001f)continue;
            blob(d*R,.295f,.031f,[&](V p){
                float u=p.dot(d),v=p.dot(d.right());
                float rad=.044f*sq(1-sat(u/length))+.0047f;
                rad*=st(0.f,.038f,length);return pair{rad-sqrtf(sq(v)+sq(u-clamp(u,-.055f,length))),rad};
            });
        }

        // Collect the perimeter drops, then draw the next second track.
        if(false)for(int i=0;i<60;i++){
            float a=tau*(i+1)/60;
            V dir=at(a);
            float r=i%5==4?.032:.0195;
            float u=(i+1)/60.f;
            float delay=-.029f*cosf(a*3);
            float q=st(-.32f+delay,.42f+delay,t);
            if(t<.55f){
                float present=t>-.39?1.f:st(i+.52,i+.99,sec);
                if(present>0){
                    float away=sin(q*M_PI);
                    float dest=a+.40f*q*q;
                    drop(at(dest)*(.91f-.89f*q),r*present*st(.93f,.73f,q),.017f,1+2.08f*away,at(a+.32f*q));
                }
            }
            if(t>0){
                float present=st(i+.45,i+1.12,sec);
                if(present>0)drop(dir*.91f,r*present*(1-aod),.028f);
            }
        }
        if(false){
            float phase=sec-floorf(sec);
            float head=floorf(sec)+.36f*phase+.64f*st(.39f,.95f,phase);
            float pulse=sin(phase*M_PI);
            float strength=t<0?st(-.32,-.61,t):st(.22,.77,t);
            V dir=at(tau*head/60.f);
            drop(dir*.91f,.052f*strength*(1-aod),.036f,1+.44f*pulse,dir.right());
        }
        for(auto &z:f)z.h=sqrtf(max(0.f,z.h));
        for(int j=0;j<n;j++)for(int i=0;i<n;i++){
            int idx=j*n+i;
            float x=(i+.5f)*k-1,y=(j+.5f)*k-1;
            float rr=x*x+y*y;
            unsigned char *p=rgba.data()+4*idx;
            if(rr>1+k){p[0]=p[1]=p[2]=p[3]=0;continue;}
            F v=f[idx];float d=v.d;
            float grad=sat(.53f+.185f*x+.33f*y+.11f*rr);
            C base=mix(C{255,217,51},C{255,150,2},grad);
            if(palette==1)base=mix(C{255,103,54},C{222,39,12},grad);
            if(palette==2)base=mix(C{249,247,228},C{217,211,181},grad);
            if(palette==3)base=mix(C{212,255,102},C{148,192,0},grad);
            C c=mix(base,C{16,13,12},marks[idx]/255.f*(1-1.f*st(-.34f,-.2f,t)*st(.37f,.12f,t)));
            auto shadow=[&](float s){int xx=i-int(.47f*s/k),yy=j-int(s/k);return (xx>=0&&yy>=0)?min(1.f,f[yy*n+xx].shadow):0.f;};
            float atten=1-.084f*v.shadow-.174f*shadow(.006f)-.09f*shadow(.013f)-.043f*shadow(.026f);
            c=c*atten;
            float cov=0; C oilPixel={0,0,0};
            if(d>-k&&i>0&&i<n-1&&j>0&&j<n-1){
                float nx=(f[idx-1].h-f[idx+1].h)*(.34f/k),ny=(f[idx-n].h-f[idx+n].h)*(.34f/k);
                float iz=1/sqrtf(1+nx*nx+ny*ny);nx*=iz;ny*=iz;
                float X=2*iz*nx,Y=2*iz*ny,Z=2*iz*iz-1;
                float s=X*.813f-Y*.582f+.145f*x,t=X*.582f+Y*.813f+.12f*y;
                C oil={6,7,10};
                oil=oil+C{28,32,39}*st(.1,.82,-t)*st(-.7,.42,Z);
                float strip=st(.54,.605,-t)*st(.86,.73,-t)*st(.8,.39,abs(s-.12f))*st(-.45,.13,Z);
                oil=oil+C{177,183,194}*strip;
                oil=oil+C{158,166,170}*(st(.49,.54,-t)*st(.59,.55,-t)*st(.72,.36,abs(s-.12f))*st(-.45,.13,Z));
                oil=oil+C{106,109,118}*(st(.60f,.65f,s)*st(.76f,.67f,s)*st(.74f,.23f,abs(t-.25f))*st(.4f,.74f,Z));
                oil=oil+C{53,55,63}*(st(.73,.89,-s)*st(-.3,.2,Z)*st(.35,-.5,t));
                oil=oil+C{74,81,95}*(st(.73,.92,t)*st(.65,.20,Z)*st(-.49f,-.25f,Z));
                oil=oil+base*(st(-.42,-.94,Z)*(.26f+.13f*Y));
                oil=oil*st(-1.f,-.85f,Z);
                cov=sat(.5f+d/k);oilPixel=oil;c=mix(c,oil,cov);
            }
            if(aod>0){
                float radius=sqrtf(rr);
                float wave=aod*1.54f-.25f-radius;
                if(aod<1)wave+=.034f*cosf(12*atan2f(y,x)+aod*3)*sinf(3.1415926f*radius);
                float ink=st(-.12f,.075f,wave);
                float edge=st(-k,k,d)*st(.022f,.009f,d)*st(.82f,.8f,radius);
                float fill=st(-k,k,d)*st(.82f,.80f,radius);
                C night=C{179,134,68}*(marks[idx]/255.f)+C{250,174,35}*(edge*.87f+fill*.13f);
                c=mix(c,C{4,4,6},ink);
                c=mix(c,night,st(.0f,.24f,wave));
            }
            auto out=[](float a){return (unsigned char)clamp(a+.5f,0.f,255.f);};
            if(layer==0){
               if(aod>0)c=C{179,134,68}*(marks[idx]/255.f);
               p[0]=out(c.r);p[1]=out(c.g);p[2]=out(c.b);p[3]=out(255*sat(.5f+(1-rr)/k*.5f));
            }else if(aod==0){
               float a=1-atten*(1-cov);
               if(a<=.00001f){p[0]=p[1]=p[2]=p[3]=0;continue;}
               p[0]=out(oilPixel.r*cov/a);p[1]=out(oilPixel.g*cov/a);p[2]=out(oilPixel.b*cov/a);p[3]=out(a*255);
            }else{
               float inside=st(-k,k,d),edge=inside*st(.022f,.009f,d);
               C night=C{32,23,5}+C{218,151,30}*edge;
               p[0]=out(night.r);p[1]=out(night.g);p[2]=out(night.b);p[3]=out(255*inside);
            }
        }
    }
};

// Write uncompressed RGBA frames to standard output in timeline order.
int main(int argc,char** argv){
 // size, exact render time, palette, layer, relative angle, ambient, masks file
 if(argc!=8)return 2;
 int n=atoi(argv[1]);float t=atof(argv[2]);palette=atoi(argv[3]);layer=atoi(argv[4]);relative=atoi(argv[5]);float ambient=atof(argv[6]);
 marks.resize(n*n);FILE *fp=fopen(argv[7],"rb");if(!fp||fread(marks.data(),1,marks.size(),fp)!=marks.size())return 1;fclose(fp);
 Paint img(n);img.draw(t,ambient);fwrite(img.rgba.data(),1,img.rgba.size(),stdout);
}
