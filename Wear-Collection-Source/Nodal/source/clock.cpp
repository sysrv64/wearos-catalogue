#include "mode.h"
#include <string>
struct V{
    float x,y;
    V operator+(V b)const{return {x+b.x,y+b.y};}
    V operator-(V b)const{return {x-b.x,y-b.y};}
    V operator*(float s)const{return {x*s,y*s};}
    float len2()const{return x*x+y*y;}
    float len()const{return sqrtf(len2());}
    V rot(float a)const{float c=cosf(a),s=sinf(a);return {x*c-y*s,x*s+y*c};}
};
struct RGB{
    float r,g,b;
    RGB operator+(RGB c)const{return {r+c.r,g+c.g,b+c.b};}
    RGB operator*(float f)const{return {r*f,g*f,b*f};}
    RGB operator*(RGB f)const{return {r*f.r,g*f.g,b*f.b};}
};
mt19937 rng(1917);
float U(){return (float)rng()/4294967296.f;}
float G(){static normal_distribution<float> dist;return dist(rng);}
V gaussian(){return {G(),G()};}
V disk(){return V{0,-sqrtf(U())}.rot(U()*2*pi);}
float sat(float x){return clamp(x,0.f,1.f);}
float step(float x){x=sat(x);return x*x*(3-2*x);}
float sq(float x){return x*x;}
template <class T> T mix(T x,T y,float s){return x*(1-s)+y*s;}


// Project sample points onto zero contours of the combined circular modes.
struct Wave{
    Mode a,b,c;
    float amp,f2;
    Wave(int h,float m):a(h,3),b(0,5),c(2*h,1),amp(m),f2(h==9?.085:.18){}
    float func(float r,float t){
        return a.eval(r,t)*1.1f+amp*b.eval(r,t)+f2*c.eval(r,t);
    }
    V deriv(V p){
        float r=p.len(),t=atan2f(p.x,-p.y);
        float fr=(func(r+.0005f,t)-func(r-.0005f,t))*1000;
        float ft=(func(r,t+.0005f)-func(r,t-.0005f))*1000/r;
        V gradient={(p.x*fr-p.y*ft)/r,(p.y*fr+p.x*ft)/r};
        return gradient*(-b.eval(r,t)/(fr*fr+ft*ft+.125f));
    }
    V sample(){
        for(;;){
            float r=sqrtf(.23+.70*U()),t=2*pi*U();
            for(int i=0;i<9;i++){
                float f=func(r,t);
                if(abs(f)<.00012)break;
                float fr=(func(r+.0005f,t)-func(r-.0005f,t))*1000;
                float ft=(func(r,t+.0005f)-func(r,t-.0005f))*1000/r;
                float a=clamp(-f/(fr*fr+ft*ft+.0001f),-.12f,.12f);
                r+=a*fr;t+=a*ft/r;
                if(r>.985||r<.435)break;
            }
            if(r<.488||r>.971||fabs(func(r,t))>.001)continue;
            return {r*sinf(t),-r*cosf(t)};
        }
    }
};
unsigned char mask[10][512][384];
struct Target{V p;float edge;};
Target glyph(int d,int slot){
    float w=d==1?.248:.307,h=.387;
    float cx=(slot&1?.176f:-.176f),cy=slot<2?-.217:.217;
    if(d==1)cx+=.014;
    if(slot==1&&d==0)cx-=.007;
    for(;;){
        int x=U()*380+2,y=U()*508+2;
        if(mask[d][y][x]<128)continue;
        float e=0;
        for(int k=0;k<12;k++){
            float t=k*pi/6.f;
            int X=x+int(16*cosf(t)),Y=y+int(17*sinf(t));
            if(X<0||X>=384||Y<0||Y>=512||mask[d][Y][X]<128)e=1;
        }
        V p={cx+w*(x/384.f-.5f),cy+h*(y/512.f-.5f)};
        return {p,e};
    }
}

// Recursively pair nearby source and target grains to limit travel.
void pairup(Target *a,Target *b,int n,int depth=0){
    if(n<=10)return;
    auto cmp=[depth](Target i,Target j){return depth%2?i.p.y<j.p.y:i.p.x<j.p.x;};
    nth_element(a,a+n/2,a+n,cmp);nth_element(b,b+n/2,b+n,cmp);
    pairup(a,b,n/2,depth+1);pairup(a+n/2,b+n/2,n-n/2,depth+1);
}
struct Particle{
    V p,q,jitter,burst;
    float sz,energy,delay,phase,theta,radius,e0,e1;
    int kind;
    V d0,d1;
};
vector<Particle> sand;
int layer=0, order=9, digitValue=0;

// Kinds 0 through 3 are digits in reading order. Kind 4 is the outer wave.
void seed(int count,int kind){
    Wave first(order,order==9?.72:.69),second(order,order==9?.72:.69);
    vector<Target> a,b;
    int before[]={digitValue,digitValue,digitValue,digitValue},after[]={digitValue,digitValue,digitValue,digitValue};
    for(int i=0;i<count;i++){
        if(kind<4){a.push_back(glyph(before[kind],kind));b.push_back(a.back());}
        else{a.push_back({first.sample(),0});b.push_back(a.back());}
    }
    pairup(&a[0],&b[0],count);
    for(int i=0;i<count;i++){
        V p=a[i].p,q=b[i].p;
        float f=U();
        float jitter=kind==4?(f<.35?.004:f<.69?.014:f<.94?.034:.082):(f<.83?.0016:f<.956?.006:.029);
        float sz=.00115f+.00162f*U()+.0010f*powf(U(),8);
        float strength=.36f+1.32f*U()*U();
        V off=gaussian()*jitter;
        float delay=.68f*p.y+.17f*p.x+.17f*G();
        V impulse=gaussian()*(kind==4?.037f:.064f);
        sand.push_back({p,q,off,impulse,sz,strength,delay,U()*6.283185f,atan2f(p.x,-p.y),p.len(),a[i].edge,b[i].edge,kind,kind==4?first.deriv(p):V{},kind==4?second.deriv(q):V{}});
    }
}

// Coordinates range from -1 to +1. Each worker owns a frame buffer.
struct Paint{
    int w;
    vector<RGB> light;
    vector<unsigned char> rgba;
    Paint(int w):w(w),light(w*w),rgba(w*w*4){}
    void dot(V p,float r,RGB color){
        float k=w*.5f,x=(p.x+1)*k-.5f,y=(p.y+1)*k-.5f,rr=r*k;
        float ext=sqrtf(rr*rr+.54f),norm=1/(ext*ext);
        float power=rr*rr*norm;
        int x0=max(0,int(x-ext)),y0=max(0,int(y-ext)),x1=min(w-1,int(x+ext)),y1=min(w-1,int(y+ext));
        for(int i=y0;i<=y1;i++)for(int j=x0;j<=x1;j++){
            float dx=j-x,dy=i-y,d=1-(dx*dx+dy*dy)*norm;
            if(d<=0)continue;
            float a=d*power*(1.32f-.56f*(dx+dy)/ext);
            RGB &here=light[i*w+j];here=here+color*a;
        }
    }
    void draw(float t,float aod){
        fill(light.begin(),light.end(),RGB{0,0,0});
        float seconds=t*pi/30.f;
        if(layer==2) for(int j=0;j<570;j++){
            float f=(j+.5)/570, angle=seconds-.154f*f;
            V pos=V{0,-.936f}.rot(angle);
            dot(pos,.0026f*(2.7f-1.6f*f),RGB{1.5,.4,.018}*(sq(1-f)*(1-aod)));
        }
        for(auto &g:sand){
            bool ring=g.kind==4;
            float switcht=(t-g.delay*(ring?.58f:.06f))/(ring?1.58f:1.16f)+.5f;
            float s=layer==3?step(switcht):0;
            float burst=4*s*(1-s);
            V p=mix(g.p,g.q,s);
            float theta=atan2f(p.x,-p.y);
            float r=p.len();
            float a=theta-seconds;
            float front=expf(-4.5f*(1-cosf(a)));
            float tick=sinf(6.2831853f*(t-r*.67f));
            float flutter=sin(t*2.5f+g.phase);
            float phase=sinf(g.phase+10*t);
            float bright=g.energy;
            RGB c;
            if(ring){
                if(aod>=1&&g.phase>3.4)continue;
                float fac=step((r-.485f)/.095f);
                float k=sin(t*1.05f+r*8.f+theta*3);
                float mod=.184f*sinf(1.82f*t+.7f)+.06f*tick+.075f*front;
                p=p+mix(g.d0,g.d1,s)*mod;
                p=p.rot(.037f*sin(t*1.1f)+.044f*sin(t*1.72f+r*12.f)+.012f*k+.062f*t);
                p=p*(1+.012f*k+.005f*tick+.016f*front);
                p=p+g.jitter*(1.04f+.16f*flutter+.15f*tick);
                p=p+g.burst*(.6f*burst)+V{-p.y,p.x}*(.105f*burst);
                float fold=step((burst-.6f)*2.5f);
                if(fold>0){float th=atan2f(p.x,-p.y);float tr=.741f+.083f*cosf(12*th+t*3)+.025f*cosf(24*th+t*6);if(g.sz<.002f)tr=.816f-.087f*cosf(12*th+t*3);p=p*(1+.91f*fold*(tr/p.len()-1))+g.jitter*(fold*.88f);}
                float y=p.len();theta=atan2f(p.x,-p.y);front=expf(-4.7f*(1-cosf(theta-seconds)));
                bright*=fac*step((.991f-y)/.062f)*step((y-.465f)/.09f);
                float azim=.5+.5*sinf(theta*3+r*13+t*.85f);
                c=mix(RGB{.106,.29,.64},RGB{.80,.92,.98},azim);
                c=mix(c,RGB{1.6,.42,.051},powf(front,.77f));
                bright*=(.74+.4*azim+.8*front)*(.83f+.2f*flutter+.09f*tick);
                bright*=1-aod*(g.phase>3.4?1:.67f);
            }else{
                float e=mix(g.e0,g.e1,s);
                if(burst>0){
                    float amp=step(1.54f*burst*burst);
                    float an=(g.kind==0?-1:g.kind==1?1:g.kind==2?-3:3)*pi/4;
                    float polar=an+(g.phase/(2*pi)-.5f)*pi*.5f;
                    float r=.262f-.123f*cosf(polar*4)+.036f*cosf(polar*8);
                    if(g.energy>.91f)r=.364f+.078f*cosf(polar*4)-.036f*cosf(polar*8);
                    V center=V{0,-r}.rot(polar+.87f*(switcht-.5f));
                    p=mix(p,center,amp)+g.burst*(burst*(1-.94f*amp));
                }
                p=p+g.jitter*(1+.19f*flutter);

                c=mix(RGB{1.08f,.93f,.72f},RGB{1.23f,1.19f,1.08f},.5f+.5f*sinf(5*p.y-3*p.x+t*.7f));
                bright*=(1.65f+.18f*flutter)*(1-.57f*burst); c=mix(c,RGB{1.35f,.53f,.082f},burst*burst);
                bright*=1-aod*(1-e*.72f);
            }
            p=p+V{phase,cosf(12*t+g.phase)}*((1-aod)*(.00075f+.003f*burst));
            dot(p,g.sz*(1+burst*.26f),c*bright);
            if(g.phase<.18f && ring){
                float glow=bright*sq(sat(phase))*(1-aod);
                dot(p,.005f,c*glow*1.4f);
                dot(p,.016f,c*glow*.115f);
            }
        }
        if(layer==2&&aod<1){
            V sec=V{0,-.936f}.rot(seconds);
            for(int j=0;j<16;j++){
                dot(sec,.032+j*.006,RGB{.22,.053,.005}*sq(1-j*.0625)*(1-aod));}
            dot(sec,.028,RGB{2.5,1.0,.027}*(1-aod));
            dot(sec,.024,RGB{10.7,3.1,.31}*(1-aod));
        }
        for(int i=0;i<w*w;i++){
            float x=(i%w+.5f)*2/w-1,y=(i/w+.5f)*2/w-1,r2=x*x+y*y;
            RGB c=light[i];
            float b=0;
            auto tone=[](float e,float b){return (unsigned char)clamp(int(255.99f*(b+(1-b)*(1-expf(-e)))),0,255);};
            if(r2>1)c={0,0,0};rgba[i*4]=tone(c.r,b*.66f);rgba[i*4+1]=tone(c.g,b*.84f);rgba[i*4+2]=tone(c.b,b);
            float aa=max({rgba[i*4],rgba[i*4+1],rgba[i*4+2]})/255.f; if(aa>0){rgba[i*4]=min(255,int(rgba[i*4]/aa));rgba[i*4+1]=min(255,int(rgba[i*4+1]/aa));rgba[i*4+2]=min(255,int(rgba[i*4+2]/aa));} rgba[i*4+3]=int(aa*255*sat(.5f+(1-r2)*w*.25f));
        }
    }
};

// Write uncompressed RGBA frames to standard output in timeline order.
int main(int argc,char**argv){
 // size, layer: 0=wave,1=digit,2=tracer,3=rosette, hour/digit, time, ambient, masks
 if(argc!=7)return 2;
 int w=atoi(argv[1]);layer=atoi(argv[2]);order=atoi(argv[3]);digitValue=order;float t=atof(argv[4]),aod=atof(argv[5]);
 FILE *fp=fopen(argv[6],"rb");if(!fp||fread(mask,1,sizeof(mask),fp)!=sizeof(mask))return 1;fclose(fp);
 if(layer==0)seed(152000,4);
 if(layer==1){order=9;seed(16100,0);}
 if(layer==3){order=9;digitValue=8;for(int k=0;k<4;k++)seed(16100,k);}
 Paint render(w);render.draw(t,aod);fwrite(render.rgba.data(),1,render.rgba.size(),stdout);
}
