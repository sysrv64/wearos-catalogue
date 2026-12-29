/*
 * Sunshift | One self-contained C++17 watch face study
 *
 * Example on Linux with GCC, ImageMagick 7 and FFmpeg (libx264)
 *
 * g++ -O3 -std=c++17 -ffast-math -fopenmp Sunshift.cpp -o sunshift
 * ./sunshift 3600 9.65 1 0 | magick -size 3600x3600 -depth 8 rgba:- -resize 2400x2400 -strip PNG32:Sunshift-Active.png
 * ./sunshift 3600 9.65 1 1 | magick -size 3600x3600 -depth 8 rgba:- -resize 2400x2400 -strip PNG32:Sunshift-Light.png
 * ./sunshift 3600 12 1 0 | magick -size 3600x3600 -depth 8 rgba:- -resize 2400x2400 -strip PNG32:Sunshift-AOD.png
 * ./sunshift 1440 0 780 0 | ffmpeg -f rawvideo -s 1440x1440 -pix_fmt rgba -framerate 60 -i - -vf scale=1080:1080:flags=lanczos:out_color_matrix=bt709,format=yuv420p -an -c:v libx264 -crf 14 -preset fast -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart Sunshift.mp4
 *
 * Arguments are square size in pixels, start time in seconds, frame count
 * and palette (0 midnight blue, 1 ice, 2 graphite, 3 sandstone).
 * The demonstration starts at 10:09:53 local time. The last frame freezes
 * in ambient mode. Use a time in the range 0 to 14 seconds.
 *
 * Solar reference: https://gml.noaa.gov/grad/solcalc/solareqns.PDF
 * The ideal horizon estimate ignores terrain. Reflections and the broad
 * shadow edges are stylized. This desktop renderer has no sensor access.
 * The DM Sans subset and its SIL OFL notice are included in this file.
 */
/*
 * SUNSHIFT  /  analog light study   •   480-unit circular screen
 * A scripted heading sweep over Almaty on Monday, 28 December 2026.
 * Outputs raw RGBA. No live sensors or system font files are needed.
 */
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <string>
#include <array>
#include <cstdint>
using namespace std;
constexpr float rad=M_PI/180.f;
constexpr float tau=M_PI*2;
inline float sat(float t){return clamp(t,0.f,1.f);}
inline float step(float a,float b,float t){float z=sat((t-a)/(b-a));return z*z*(3-2*z);}
inline float sq(float t){return t*t;}
struct V{
    float x,y;
    V operator+(V q)const{return{x+q.x,y+q.y};}
    V operator-(V q)const{return{x-q.x,y-q.y};}
    V operator*(float a)const{return{x*a,y*a};}
    V right()const{return{-y,x};}
    float dot(V p)const{return x*p.x+y*p.y;}
    float len()const{return sqrtf(x*x+y*y);}
};
V vectorAt(float a){return {sinf(a*rad),-cosf(a*rad)};}
struct C{
    float r,g,b;
    C operator+(C q)const{return{r+q.r,g+q.g,b+q.b};}
    C operator*(float a)const{return{a*r,a*g,a*b};}
};
C mix(C a,C b,float t){return a*(1-t)+b*t;}
float grain(unsigned int a){
    a^=a>>16;a*=0x7feb352dU;a^=a>>15;a*=0x846ca68bU;a^=a>>16;
    return (a&65535)/65535.f-.5f;
}
using Contour=vector<array<int,3>>;
vector<Contour> glyph[128];
void loadType(){
    glyph['M']={{{69,0},{69,700},{230,700},{444,263},{444,263},{656,700},{817,700},{817,0},{682,0},{682,470},{682,470},{497,98},{390,98},{204,470},{204,470},{204,0}}};
    glyph['O']={{{392,-12},{290,-12,1},{212,34},{134,80,1},{90,161},{46,243,1},{46,350},{46,457,1},{90,538},{134,620,1},{212,666},{290,712,1},{392,712},{495,712,1},{573,666},{651,620,1},{694,538},{738,457,1},{738,350},{738,243,1},{694,161},{651,80,1},{573,34},{495,-12,1},{392,-12}},{{392,109},{456,109,1},{502,138},{549,168,1},{575,222},{601,276,1},{601,350},{601,425,1},{575,478},{549,532,1},{502,561},{456,590,1},{392,590},{329,590,1},{282,561},{235,532,1},{209,478},{183,425,1},{183,350},{183,276,1},{209,222},{235,168,1},{282,138},{329,109,1},{392,109}}};
    glyph['N']={{{69,0},{69,700},{204,700},{526,217},{526,217},{526,700},{661,700},{661,0},{526,0},{204,482},{204,482},{204,0}}};
    glyph['0']={{{352,-12},{257,-12,1},{188,34},{119,80,1},{82,161},{46,243,1},{46,350},{46,457,1},{82,538},{119,620,1},{187,666},{256,712,1},{352,712},{448,712,1},{516,666},{585,620,1},{621,538},{658,457,1},{658,350},{658,243,1},{621,161},{585,80,1},{516,34},{448,-12,1},{352,-12}},{{352,109},{402,109,1},{440,138},{478,168,1},{499,222},{521,276,1},{521,350},{521,425,1},{499,478},{478,532,1},{440,561},{402,590,1},{352,590},{302,590,1},{264,561},{226,532,1},{204,478},{183,425,1},{183,350},{183,276,1},{204,222},{226,168,1},{264,138},{302,109,1},{352,109}}};
    glyph['1']={{{155,0},{155,545},{31,512},{31,620},{213,700},{295,700},{295,0}}};
    glyph['2']={{{50,0},{50,99},{114,150,1},{174,201},{235,252,1},{283,302},{331,353,1},{359,401},{387,449,1},{387,494},{387,522,1},{377,545},{367,569,1},{345,583},{324,598,1},{289,598},{254,598,1},{230,582},{206,566,1},{194,539},{182,513,1},{182,480},{51,480},{54,557,1},{86,609},{118,661,1},{172,686},{226,712,1},{293,712},{367,712,1},{418,684},{469,657,1},{495,610},{522,563,1},{522,502},{522,456,1},{505,412},{489,368,1},{459,326},{430,285,1},{393,247},{356,209,1},{316,174},{276,140,1},{238,110},{539,110},{539,0}}};
    glyph['3']={{{300,-12},{232,-12,1},{175,13},{118,38,1},{84,89},{50,140,1},{48,218},{180,218},{181,185,1},{195,158},{209,132,1},{236,116},{263,101,1},{300,101},{335,101,1},{360,115},{385,129,1},{398,152},{411,175,1},{411,205},{411,240,1},{393,263},{376,287,1},{345,299},{315,311,1},{276,311},{224,311},{224,422},{276,422},{325,422,1},{358,445},{392,468,1},{392,514},{392,552,1},{367,575},{343,598,1},{299,598},{251,598,1},{224,570},{197,542,1},{194,501},{62,501},{65,567,1},{95,614},{126,662,1},{178,687},{230,712,1},{299,712},{372,712,1},{422,686},{473,661,1},{499,618},{525,575,1},{525,525},{525,484,1},{509,452},{494,420,1},{468,399},{442,378,1},{411,369},{450,361,1},{479,338},{509,316,1},{525,281},{542,246,1},{542,200},{542,143,1},{514,94},{487,46,1},{432,17},{378,-12,1},{300,-12}}};
    glyph['4']={{{389,0},{389,127},{45,127},{45,234},{371,700},{524,700},{524,244},{615,244},{615,127},{524,127},{524,0}},{{189,244},{398,244},{398,551},{398,551}}};
    glyph['5']={{{319,-12},{243,-12,1},{187,15},{132,42,1},{101,89},{70,136,1},{65,196},{197,196},{204,157,1},{237,130},{270,103,1},{320,103},{356,103,1},{383,121},{410,139,1},{425,169},{440,200,1},{440,239},{440,279,1},{424,308},{409,337,1},{382,353},{356,369,1},{322,369},{279,369,1},{248,348},{218,328,1},{205,299},{74,299},{132,700},{525,700},{525,582},{232,582},{203,426},{225,449,1},{262,463},{299,478,1},{345,478},{402,478,1},{444,458},{486,439,1},{514,405},{542,372,1},{556,329},{570,287,1},{570,240},{570,185,1},{551,139},{533,93,1},{499,59},{466,25,1},{420,6},{375,-12,1},{319,-12}}};
    glyph['6']={{{332,-12},{253,-12,1},{198,17},{144,46,1},{111,95},{79,144,1},{64,204},{50,265,1},{50,327},{50,445,1},{83,531},{116,617,1},{178,664},{240,712,1},{328,712},{402,712,1},{453,683},{504,655,1},{532,609},{560,563,1},{565,510},{439,510},{431,554,1},{402,577},{373,601,1},{327,601},{284,601,1},{252,575},{220,549,1},{202,497},{185,445,1},{182,366},{182,365,1},{182,363},{182,361,1},{182,360},{198,387,1},{224,408},{250,429,1},{284,441},{318,453,1},{356,453},{414,453,1},{464,425},{514,397,1},{545,346},{576,295,1},{576,225},{576,162,1},{545,107},{515,53,1},{460,20},{405,-12,1},{332,-12}},{{324,104},{360,104,1},{387,119},{415,134,1},{431,160},{447,187,1},{447,221},{447,257,1},{431,283},{415,309,1},{387,324},{359,339,1},{323,339},{288,339,1},{260,324},{232,309,1},{215,282},{199,256,1},{199,222},{199,187,1},{215,160},{232,134,1},{260,119},{289,104,1},{324,104}}};
    glyph['7']={{{111,0},{368,585},{29,585},{29,700},{506,700},{506,605},{251,0}}};
    glyph['8']={{{316,-12},{245,-12,1},{186,14},{128,40,1},{94,87},{60,134,1},{60,196},{60,239,1},{74,274},{89,309,1},{115,336},{141,363,1},{177,377},{132,398,1},{104,437},{77,476,1},{77,525},{77,574,1},{104,617},{131,660,1},{184,686},{237,712,1},{316,712},{395,712,1},{448,686},{501,660,1},{528,617},{555,574,1},{555,525},{555,477,1},{527,437},{500,398,1},{455,377},{491,362,1},{517,335},{544,309,1},{558,274},{573,239,1},{573,196},{573,134,1},{538,87},{504,40,1},{446,14},{388,-12,1},{316,-12}},{{316,101},{378,101,1},{409,131},{440,161,1},{440,207},{440,258,1},{407,287},{375,317,1},{316,317},{258,317,1},{224,287},{191,258,1},{191,207},{191,161,1},{223,131},{255,101,1},{316,101}},{{316,416},{367,416,1},{394,442},{422,468,1},{422,509},{422,553,1},{394,577},{367,602,1},{316,602},{266,602,1},{238,577},{210,553,1},{210,508},{210,468,1},{238,442},{266,416,1},{316,416}}};
    glyph['9']={{{306,-12},{233,-12,1},{182,16},{131,45,1},{103,91},{76,137,1},{70,190},{196,190},{205,146,1},{233,122},{262,99,1},{308,99},{351,99,1},{382,124},{414,150,1},{432,201},{450,253,1},{452,329},{452,332,1},{452,335},{452,338,1},{452,340},{438,314,1},{411,292},{384,271,1},{350,259},{317,247,1},{279,247},{222,247,1},{171,275},{120,303,1},{89,354},{58,405,1},{58,475},{58,539,1},{89,593},{120,647,1},{175,679},{230,712,1},{302,712},{382,712,1},{436,683},{490,654,1},{522,605},{555,556,1},{569,495},{584,435,1},{584,373},{584,256,1},{551,169},{519,83,1},{457,35},{395,-12,1},{306,-12}},{{311,361},{347,361,1},{374,376},{402,391,1},{418,417},{435,444,1},{435,478},{435,513,1},{418,540},{402,567,1},{374,581},{346,596,1},{310,596},{275,596,1},{247,581},{219,566,1},{203,540},{188,514,1},{188,479},{188,444,1},{203,417},{219,391,1},{247,376},{275,361,1},{311,361}}};
    glyph[':']={{{127,-5},{89,-5,1},{66,17},{43,40,1},{43,73},{43,106,1},{66,128},{89,151,1},{127,151},{163,151,1},{186,128},{209,106,1},{209,73},{209,40,1},{186,17},{163,-5,1},{127,-5}},{{127,361},{89,361,1},{66,383},{43,406,1},{43,439},{43,472,1},{66,494},{89,517,1},{127,517},{163,517,1},{186,494},{209,472,1},{209,439},{209,406,1},{186,383},{163,361,1},{127,361}}};
}
// Approximate local solar position following the NOAA fractional-year equations.
// 28 Dec 2026, Almaty. Level face, ideal horizon, supplied true heading.
struct Sun {
    double elevation,azimuth;
    int sunset;
    Sun(double minutes) {
        constexpr double deg=M_PI/180, lat=43.24*deg, lon=76.89, utc=5;
        double g=2*M_PI/365*(361+(minutes-720)/1440);
        double correction=229.18*(.000075+.001868*cos(g)-.032077*sin(g)
                         -.014615*cos(2*g)-.040849*sin(2*g));
        double dec=.006918-.399912*cos(g)+.070257*sin(g)-.006758*cos(2*g)
                 +.000907*sin(2*g)-.002697*cos(3*g)+.00148*sin(3*g);
        double noon=720-4*lon-correction+60*utc;
        double H=deg*(minutes-noon)/4;
        azimuth=180+atan2(sin(H),cos(H)*sin(lat)-tan(dec)*cos(lat))/deg;
        elevation=asin(sin(lat)*sin(dec)+cos(lat)*cos(dec)*cos(H))/deg;
        double a=cos(90.833*deg)/(cos(lat)*cos(dec))-tan(lat)*tan(dec);
        sunset=lround(noon+4*acos(clamp(a,-1.,1.))/deg);
    }
};
// Scan convert the small embedded outline subset once at the output resolution.
struct Labels{
    const int n;
    const float k;
    vector<unsigned char> layer;
    Labels(int size):n(size),k(n/480.f),layer(n*n){}
    V screen(V p)const{return {(p.x+240)*k,(240+p.y)*k};}
    void polygon(const vector<vector<V>>&lines,int ink){
        vector<vector<float>> rows(n);
        for(auto &line:lines){
            V last=screen(line.back());
            for(V v:line){
                V a=last,b=screen(v);last=b;
                if(a.y>b.y)swap(a,b);
                int start=max(0,int(ceilf(a.y-.5f))),end=min(n,int(ceilf(b.y-.5f)));
                for(int y=start;y<end;y++)
                    rows[y].push_back(a.x+(y+.5f-a.y)*(b.x-a.x)/(b.y-a.y));
            }
        }
        for(int j=0;j<n;j++){
            auto &row=rows[j];sort(row.begin(),row.end());
            for(size_t i=0;i+1<row.size();i+=2)
                for(int x=max(0,int(ceilf(row[i]-.5f)));x<min(n,int(ceilf(row[i+1]-.5f)));x++)
                    layer[n*j+x]=ink;
        }
    }
    void label(string text,V at,float h,int ink,float tracking=.10f){
        float x=0,s=h/700;
        vector<vector<V>> lines;
        for(unsigned char c:text){
            int lo=10000,hi=-1000;
            for(auto &a:glyph[c])for(auto q:a){lo=min(lo,q[0]);hi=max(hi,q[0]);}
            auto point=[&](auto v){return V{x+(v[0]-lo)*s,(350-v[1])*s};};
            for(auto &a:glyph[c]){
                lines.push_back({});
                auto &line=lines.back();
                for(int i=0;i<(int)a.size();i++){
                    V q=point(a[i]);
                    if(!a[i][2])line.push_back(q);
                    else{
                        V start=line.back(),end=point(a[(i+1)%a.size()]);
                        for(int j=1;j<=10;j++){
                            float t=.1f*j;
                            line.push_back(start*sq(1-t)+q*(2*t*(1-t))+end*sq(t));
                        }
                        i++;
                    }
                }
            }
            x+=(hi-lo)*s+tracking*h;
        }
        for(auto &a:lines)for(auto &q:a)q=q+at-V{(x-tracking*h)*.5f,0};
        polygon(lines,ink);
    }
    void line(V a,V b,float w,int ink){
        V v=b-a;
        V lo=screen({min(a.x,b.x)-w,min(a.y,b.y)-w}),hi=screen({max(a.x,b.x)+w,max(a.y,b.y)+w});
        float d=1/max(.00001f,v.dot(v));
        for(int j=max(0,int(lo.y));j<min(n,int(hi.y+1));j++)
        for(int i=max(0,int(lo.x));i<min(n,int(hi.x+1));i++){
            V p=V{(i+.5f)/k-240,(j+.5f)/k-240}-a;
            if((p-v*sat(p.dot(v)*d)).len()<w*.5f)layer[j*n+i]=ink;
        }
    }
    void ring(V center,float r,float w,int ink,float a=-180,float b=180){
        for(int i=0;i<64;i++)
            line(center+vectorAt(a+(b-a)*i/64)*r,center+vectorAt(a+(b-a)*(i+1)/64)*r,w,ink);
    }
    void build(int style){
        label("MON",{100,-17},13.3,2,.065f);
        label("28",{100,12},23.6,1,.066f);
        label(to_string(lround(Sun(609.85).elevation)),{-103,12},22.6,1);
        ring({-83,4},2.8,2.1,1);
        V sun{-95,-22};
        line(sun,sun,9.2,2);
        for(int i=0;i<8;i++)line(sun+vectorAt(45*i)*6.9f,sun+vectorAt(45*i)*8.4f,1.7f,2);
        line({-114,-10},{-87,-10},2,2);
        line({-114,-10},{-104,-19},2,2);
        V down{0,86};
        ring(down,8.6f,2.5f,2,-90,90);
        line({-14,86},{14,86},2.5,2);
        line({-7,91},{7,91},2.3,2);
        line({0,70},{0,65},2.4,2);
        line({-3.4,68},{0,71.3},2.2,2);
        line({3.4,68},{0,71.3},2.2,2);
        int sunset=Sun(720).sunset;
        string fmt=to_string(sunset/60)+":"+(sunset%60<10?"0":"")+to_string(sunset%60);
        label(fmt,{0,112},18.3,1,.09);
        for(int i=0;i<60;i++){
            V u=vectorAt(i*6.f);
            if(i%5==0)line(u*217,u*225,3.35,3);
            else if(style>=2)line(u*220,u*225,1.4,4);
        }
    }
};
struct Baton{
    V dir;
    float start,end,width;
    float distance(V p)const{
        float u=p.dot(dir),v=p.dot(dir.right());
        return sqrtf(sq(v)+sq(u-clamp(u,start,end)))-width;
    }
    V offset(V p)const{return p-dir*clamp(p.dot(dir),start,end);}
};
struct Frame{
    int n,style;
    float k;
    vector<unsigned char> rgba;
    Frame(int n,int style):n(n),style(style),k(480.f/n),rgba(n*n*4){}
    void draw(float t,float bearing,const Labels& labels){
        const float seconds=53+t;
        const Sun solar(609+seconds/60);
        const float projection=1/tanf(rad*solar.elevation);
        const float aod=step(10.15f,11.5f,t);
        V north=vectorAt(bearing-solar.azimuth);
        const V sun=vectorAt(bearing);
        const V minDir=vectorAt((9+seconds/60)*6);
        const V hrDir=vectorAt((10+(9+seconds/60)/60)*30);
        const V secDir=vectorAt(seconds*6);
        const Baton hour{hrDir,127.f,193,13},minute{minDir,28,197,10.f};
        const Baton second{secDir,-37,208,1.5},weight{secDir,-53,-20,4.95f};
        const float inner=146;
        const bool light=(style==1||style==3);
        const C pearl=light?C{30,50,68}:C{238,247,255},accent=light?C{255,83,30}:C{255,106,48};
        const V source=sun*222;
        for(int j=0;j<n;j++)for(int i=0;i<n;i++){
            int h=j*n+i;
            auto out=rgba.data()+4*h;
            V p={(i+.5f)*k-240,(j+.5f)*k-240};
            float r=p.len();
            if(r>240+k){out[0]=out[1]=out[2]=out[3]=0;continue;}
            float along=p.dot(sun),side=p.dot(sun.right());
            float facing=along/max(r,.001f);
            float far=240-along;
            float sunD=(p-source).len();
            float glow=sq(sat(1-sunD/125));
            float radial=sat(.46f+.49f*along/240);
            float rim=step(inner-.45f,inner+.35f,r);
            C floor=mix({9,21,38},{48,80,103},radial);
            C ledge=mix({17,40,67},{93,136,161},radial);
            if(style==1){
                floor=mix({152,185,211},{230,238,247},radial);
                ledge=mix({125,161,200},{205,231,244},radial);
            }else if(style==2){
                floor=mix({14,16,21},{51,51,59},radial);
                ledge=mix({26,28,32},{80,82,91},radial);
            }else if(style==3){
                floor=mix({206,190,163},{243,232,210},radial);
                ledge=mix({184,161,140},{235,213,189},radial);
            }
            C c=mix(floor,ledge,rim);
            
            float innerShade=.10f*sat(1-abs(r-inner)/10)*(1-rim);
            c=c*(1-innerShade-.085f*step(218,250,r));
            c=c+C{72,76,86}*(step(1.3f,.2f,abs(r-inner-1))*(.2f+.6f*max(0.f,-facing)));
            float beam=expf(-sq(side/(40+.22f*far)))*sq(sat(1-far/347.f));
            float halo=expf(-sq(side/96))*step(6,260,along);
            if(light){
                c=mix(c,{255,226,167},.59f*beam+.45f*halo);
                c=c+C{34,21,18}*glow;
            }else{
                c=mix(c,{213,104,61},.55f*beam+.26f*halo);
                c=c+C{89,72,23}*glow;
            }
            c=c+C{1,1,1}*(grain(h)*7);
            auto mark=labels.layer[h];
            float nd=(p-north*221).len();
            if(mark==3||mark==4)c=mix(c,pearl,(mark==3?.70f:.38f)*step(14,28,min(sunD,nd)));
            // A fluted inner lip scatters a small fan of light.
            if(r>150 && along>126 && sunD<94){
                float q=atan2f(side,222-along);
                float rays=sq(sq(.5f+.5f*cosf(q*24)))*step(1.5f,0,abs(q));
                float strength=step(10,18,sunD)*step(83,14,sunD);
                if(light)c=mix(c,{255,153,49},strength*rays*.42f);
                else c=c+C{78,68,34}*(strength*rays);
            }
            c=c+C{48,36,27}*expf(-sunD*.076f);
            c=mix(c,light?C{239,110,15}:C{255,207,90},sat(11.75f-sunD));
            c=mix(c,light?C{255,180,34}:C{255,237,159},sat(9.65f-sunD));
            c=mix(c,light?C{252,127,5}:C{255,253,231},sat(8.25f-sunD));
            // Contact shadows projected from the three heights above the dial.
            auto shade=[&](Baton b,float d,float blur){
                return step(blur,-blur,b.distance(p+sun*d));
            };
            float ledgeDrop=1.35f*(1-rim);
            float occ=0;
            if(r>80)occ+=.53f*shade(hour,(6.3f+ledgeDrop)*projection,5)+.17f*shade(hour,8,14);
            occ+=.57f*shade(minute,(8.1f+ledgeDrop)*projection,6)+.15f*shade(minute,12,19);
            occ+=.16f*shade(second,(10.5f+ledgeDrop)*projection,6)+.23f*shade(weight,(10.5f+ledgeDrop)*projection,7);
            c=c*(1-sat(occ)*(light?.565f:.94f));
            if(nd<14){
                // Upright N moves with true north. A tick behind it fades to keep the letter clear.
                V m=p-north*221;
                float l=max(abs(m.x)-5.2f,abs(m.y)-7.f);
                float arms=max(abs(abs(m.x)-4.6f)-1.28f,abs(m.y)-7.f);
                c=mix(c,pearl,sat(.5f-min(arms,max(l,abs(m.x-.68f*m.y)-1.49f))));
            }
            if(mark==1)c=pearl;
            if(mark==2)c=light?C{161,67,14}:C{255,167,84};
            auto hand=[&](Baton b,C paint){
                V off=b.offset(p);
                float d=off.len(),q=b.width-d;
                if(q<-.7f)return;
                float edge=step(3,0,q);
                float spec=off.dot(sun)/max(.001f,d);
                float lighting=1-edge*.23f+edge*spec*.35f;
                c=mix(c,paint*lighting+C{15,10,6}*radial,sat(q+.5f));
            };
            hand(hour,pearl);
            hand(minute,pearl);
            c=mix(c,accent,sat(.5f-second.distance(p)));
            c=mix(c,accent,sat(.5f-weight.distance(p)));
            c=mix(c,pearl,sat(12.5f-r));
            c=mix(c,{21,28,38},sat(8.7f-r));
            c=mix(c,accent,sat(4.6f-r));
            if(aod>0){
                C night={0,0,0};
                if(mark==1)night={135,154,173};
                if(mark==2)night={179,96,51};
                if(mark==3)night={72,85,100};
                float a=hour.distance(p),b=minute.distance(p);
                float outline=sat(2.3f-min(abs(a+1.65f),abs(b+1.65f)));
                float fill=sat(.5f-min(a,b));
                night=mix(night,{155,174,193},max(fill*.099f,outline));
                night=mix(night,{201,124,68},sat(2.2f-fabsf(r-8)));
                c=mix(c,night,aod);
            }
            auto byte=[](float v){return (unsigned char)clamp(v+.5f,0.f,255.f);};
            out[0]=byte(c.r);out[1]=byte(c.g);out[2]=byte(c.b);out[3]=byte(255*sat(.5f+(240-r)/k));
        }
    }
};
// Simulated compass heading, measured clockwise from geographic north.
// Replace this with orientation samples to drive the same horizontal face.
float heading(float t){
    return 175 - 103*step(.5f,3.7f,t)
               + 170*step(3.65f,7.05f,t)
               - 70*step(7.1f,9.65f,t)
               + 3.5f*step(9.5f,10.45f,t)
               + 1.2f*sinf(t*2.1f);
}
int main(int argc,char**argv){
    if(argc!=5){
        fprintf(stderr,"Usage: sunshift WIDTH START_SECONDS FRAMES PALETTE > frames.rgba\n");
        return 2;
    }
    int n=atoi(argv[1]),frames=atoi(argv[3]),style=atoi(argv[4]);
    float start=atof(argv[2]);
    if(n<128||n>4800||frames<1||style<0||style>3||start<0||start+(frames-1)/60.f>14) return 2;
    loadType();
    Labels ink(n);ink.build(style);
    #pragma omp parallel num_threads(6) if(frames>1)
    {
        Frame f(n,style);
        #pragma omp for ordered schedule(dynamic,1)
        for(int i=0;i<frames;i++){
            float t=min(11.5f,start+i/60.f);
            Sun sun(609+(53+t)/60);
            f.draw(t,sun.azimuth-heading(t),ink);
            #pragma omp ordered
            fwrite(f.rgba.data(),1,f.rgba.size(),stdout);
        }
    }
}
/*
Digit and date outlines converted from DM Sans Bold.
Copyright 2014 The DM Sans Project Authors (https://github.com/googlefonts/dm-fonts)

This Font Software is licensed under the SIL Open Font License, Version 1.1.
This license is copied below, and is also available with a FAQ at:
https://scripts.sil.org/OFL


-----------------------------------------------------------
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
-----------------------------------------------------------

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide
development of collaborative font projects, to support the font creation
efforts of academic and linguistic communities, and to provide a free and
open framework in which fonts may be shared and improved in partnership
with others.

The OFL allows the licensed fonts to be used, studied, modified and
redistributed freely as long as they are not sold by themselves. The
fonts, including any derivative works, can be bundled, embedded, 
redistributed and/or sold with any software provided that any reserved
names are not used by derivative works. The fonts and derivatives,
however, cannot be released under any other type of license. The
requirement for fonts to remain under this license does not apply
to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright
Holder(s) under this license and clearly marked as such. This may
include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the
copyright statement(s).

"Original Version" refers to the collection of Font Software components as
distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting,
or substituting -- in part or in whole -- any of the components of the
Original Version, by changing formats or by porting the Font Software to a
new environment.

"Author" refers to any designer, engineer, programmer, technical
writer or other person who contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining
a copy of the Font Software, to use, study, copy, merge, embed, modify,
redistribute, and sell modified and unmodified copies of the Font
Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components,
in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled,
redistributed and/or sold with any software, provided that each copy
contains the above copyright notice and this license. These can be
included either as stand-alone text files, human-readable headers or
in the appropriate machine-readable metadata fields within text or
binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font
Name(s) unless explicit written permission is granted by the corresponding
Copyright Holder. This restriction only applies to the primary font name as
presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
Software shall not be used to promote, endorse or advertise any
Modified Version, except to acknowledge the contribution(s) of the
Copyright Holder(s) and the Author(s) or with their explicit written
permission.

5) The Font Software, modified or unmodified, in part or in whole,
must be distributed entirely under this license, and must not be
distributed under any other license. The requirement for fonts to
remain under this license does not apply to any document created
using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are
not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.

*/
