const {run,rad,sin,cos,round,abs,PI,min,max,atan2,sqrt,floor,clamp,smooth,dot,box,path,line,ring,group,move,rotate,opacity,mix,tint,pad,label,render,fs}=require('./core')
const {world,project}=require('./world')
const green='#A5FFC3',mint='#63FFA7',white='#C9FFD2',orange='#FFBB61',dark='#00190D'
const C=[240,392]
const track=(a,r=310)=>[240+sin(a)*r,C[1]-r*cos(a)]
const xy=pt=>pt.map(n=>n.toFixed(2)).join(',')
const link=(p,q,c,w)=>line(...p,...q,c,w)
function satellite(t,night,theta){
 const ink=night?'#57A880':green,dim=night?'#2A775C':mint
 let s=''
 const tilt=rad(32*sin(t*.56-.8)),rot=rad(11)*sin(t*.34)
 function proj(x,y,z){
    const h=y*cos(tilt)-z*sin(tilt),depth=z*cos(tilt)+y*sin(tilt)
    const u=x*cos(rot)+depth*sin(rot),v=depth*cos(rot)-x*sin(rot),scale=420/(420-v)
    return [u*scale,h*scale]
 }
 function poly(pts,c,w=0){return path('M'+pts.map(p=>xy(proj(...p))).join('L')+'Z',w?dark:c,w?c:'none',w)}
 function strip(x,y,z,w,h,c,a=0){return poly([[x,y,z],[x+w,y,z],[x+w,y+h,z],[x,y+h,z]],c,a)}
 for(let side of [-1,1]){
  const edge=side==1?24:-63
  s+=strip(side*8,-1.5,0,side*18,3,ink)
  s+=strip(side*16,-3.3,0,side*5,6.6,dim)
  s+=strip(edge,-10.65,0,39,21.3,ink,1.9)
  if(!night)for(let i=0;i<6;i++)for(let j=0;j<3;j++){
   let spec=sin(.86*t+i*.42*side+j*.24+side)
   let tone=mix('#16865A','#9CFFB2',.24+.07*((i+j)%2)+.68*spec**10)
   s+=strip(edge+1.8+i*6.15,-8.85+6.25*j,.1,5,5,tone)
  }
  else s+=run(3,i=>link(proj(edge+9.75*(i+1),-10,0),proj(edge+9.75*(i+1),10,0),dim,1.5))
 }
 s+=line(0,-12,0,-25,dim,1.5)+box(-2,-26,4,4,ink)+line(-7,-9,-12,-20,ink,1.8)
 s+=path('M-12 -8L-6 -14H6L12 -8V9L7 14H-7L-12 9Z',dark,ink,2)
 s+=box(-8,-7,16,13,ink)+box(-5,-4,10,7,dark)+box(-3,-2,6,3,night?dim:orange)
 s+=line(0,10,0,18,ink,4)+move(0,15,rotate(theta,0,0,path('M-14 6 Q0 -9 14 6Z',ink)+line(0,6,0,11,dim,1.6)+dot(0,11,2,ink)))
 return s
}
function stars(t,night){
 let seed=39134
 const rnd=()=>((seed=(seed*16807)%2147483647)/2147483647)
 let out=''
 for(let i=0;i<340;i++){
   const x=30+420*rnd(),y=13+315*rnd(),a=rnd(),v=sin(t*1.3+i),size=(a>.89?2.4:1.6)
   if(abs(Math.hypot(x-240,y-392)-310)<9||y>309&&a>.95)continue; if((x-240)**2+(y-240)**2>220**2||y>149&&y<314)continue
   let c=tint('#95FFCA',night?.3:.14+a*.47+v*.15)
   if(a>.957&&!night)out+=box(x-size*1.5,y-.73,size*3,1.46,c)+box(x-.75,y-1.5*size,1.5,3*size,c)
   else out+=box(x-size/2,y-size/2,size,size,c)
 }
 return out
}
function frame(t=0,night=false,style='vt',start=10*3600+9*60+54){
 const time=start+t,hh=floor(time/3600)%24,mm=floor(time/60)%60,sec=time%60,phase=night?0:time%1
 if(night)t=t>=11.99?12:2.5
 const angle=(t-6)*3.17,a=rad(angle),[sx,sy]=track(a)
 const theta=atan2(sx-240,185-sy)*180/PI-angle
 let s='<defs><clipPath id="face"><circle cx="240" cy="240" r="240"/></clipPath><radialGradient id="bg" cx=".5" cy=".42" r=".57"><stop stop-color="#02110A"/><stop offset="1" stop-color="#000502"/></radialGradient><linearGradient id="sea" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#073C2A"/><stop offset=".25" stop-color="#021810"/><stop offset="1" stop-color="#000403"/></linearGradient></defs><g clip-path="url(#face)">'
 s+=dot(240,240,240,night?'#000000':'url(#bg)')
 s+=stars(t,night)
 if(!night){
 for(let i=-27;i<=27;i++){
   const u=rad(i*1.245)
   const fade=smooth((abs(a-u)-.213)/.05)
   s+=opacity(fade,line(...track(u,308),...track(u,i%5===0?316:311.3),u<a?'#65CE91':'#357251',i%5===0?2.1:1.55))
 }
 }
 if(!night)for(let i=0;i<3;i++){
   const u=(phase+i)/3, r=17+u*40
   const x=sin(.25)*r,y=cos(.25)*r
   s+=move(sx,sy,rotate(angle,0,0,move(0,15,rotate(theta,0,0,path('M'+[-x,y]+'Q'+[0,r+2,x,y],'none',tint(orange,(1-u*.8)*smooth(u*10)*smooth((1-u)*12)),2.5-u)))))
 }
 s+=move(sx,sy,rotate(angle,0,0,satellite(t,night,theta)))
 const width=style==='vt'?74:71,h=style==='vt'?96:93,y=215
 const ink=night?'#6FA580':white
 s+=label(pad(hh),style,h,127,y,ink,87,width)+label(pad(mm),style,h,353,y,ink,87,width)
 for(let [j,cy] of [194,236].entries()){
 const f=night?0:Math.exp(-(((phase-.37-.22*j)*8)**2))
 const r=night?6:9+f*1.45
 s+=box(240-r,cy-r,r*2,r*2,night?'#8AA083':mix('#FFAC4E','#FFFFCA',f))
 }
 if(!night){
   let stamp='SUN 27 DEC',sync=false,l=sec
   if(l>57.8){stamp='TIME SYNC'.slice(0,floor((l-57.8)*12));sync=true}
   if(l<1.65){stamp='SYNC OK'.slice(0,floor(l*16)+1);sync=true}
   if(l>=1.65&&l<2.45)stamp=stamp.slice(0,floor((l-1.65)*13))
   let xx=238-(9-(stamp.length-1))*.5*18.5
   s+=label('>', 'vt',21,122,296,orange)
   s+=label(stamp,'plex',18,xx,296,sync?orange:mint,18.5,0,.32)
   if(phase<.56||stamp.length<7)s+=box(xx+stamp.length*9.25+5,286,12,21,sync?orange:mint)
 }
 let center=31+1.5*(t-6)
 s+=world(center,night)
 if(!night){
  const [x,y]=project(rad(32-center),rad(31))
  const f=(phase+.18)%1
  s+=dot(x,y,10,'#001307')+ring(x,y,10,orange,1.7)+dot(x,y,4.25,orange)
  s+=opacity(1-f,ring(x,y,12+19*f,orange,2))
  if(sec<1.35)s+=opacity(1-sec/1.35,ring(x,y,14+sec*85,orange,2.4))
 }
 s+='</g>'
 return s
}
module.exports={frame}
