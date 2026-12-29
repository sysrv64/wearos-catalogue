const {run,rad,sin,cos,round,abs,PI,min,max,atan2,sqrt,floor,clamp,smooth,dot,box,path,line,ring,group,move,rotate,opacity,mix,tint,pad,label,render,fs}=require('./core')
const geo=require('./data/land.json')
const mask=render(geo.features.map(f=>path(f.geometry.coordinates.map(p=>'M'+p.map(([x,y])=>[(x+180)*5,(90-y)*5]).join('L')+'Z').join(''),'white')).join(''),1800,1800,900).pixels
const land=(lon,lat)=>mask[(floor((90-lat)*5)*1800+floor(((lon+540)%360)*5))*4]>127
const R=257,cy=589,tilt=rad(-26)
function project(a,b){
 let x=sin(a)*cos(b),y=sin(b),z=cos(a)*cos(b)
 return [240+R*x,cy-R*(y*cos(tilt)-z*sin(tilt)),z*cos(tilt)+y*sin(tilt)]
}
const dots=[]
for(let lat=-20;lat<73;lat+=1.00){
 let n=round(356*cos(rad(lat)))
 for(let j=0;j<n;j++){
   const lon=j*360/n-180
   if(land(lon,lat))dots.push([lon,lat,cos(rad(lat)),sin(rad(lat))])
 }
}
const xy=(x,y)=>x.toFixed(2)+','+y.toFixed(2)
function world(center,night=false){
 let d='',ridges=Array.from({length:25},()=>''),tr=[]
 function line3d(f,n){
  let s='',on=false
  for(let i=0;i<=n;i++){
   let [x,y,z]=f(i)
   if(z<0||y>482||x<0||x>480){on=false;continue}
   s+=(on?'L':'M')+xy(x,y);on=true
  }
  if(s)tr.push(s)
 }
 for(let lat=-15;lat<=75;lat+=15)line3d(i=>project(rad(-110+i),rad(lat)),220)
 for(let lon=-180;lon<=180;lon+=15)line3d(i=>project(rad(lon-center),rad(i-30)),120)
 const rim='M0 '+(cy-sqrt(R*R-240*240))+' A'+R+' '+R+' 0 0 1 480 '+(cy-sqrt(R*R-240*240))
 d+=path(rim+'V490H0Z',night?'#000000':'url(#sea)')
 d+=path(tr.join(''),'none',night?'#103728':'#137251',.77)
 if(!night)for(let [lon,lat,c,s] of dots){
   const a=rad(lon-center),dx=R*sin(a)*c,z=cos(a)*c
   if(abs(dx)>228||z*cos(tilt)+s*sin(tilt)<.118)continue
   const y=cy-R*(s*cos(tilt)-z*sin(tilt))
   if(y>480||dx*dx+(y-240)**2>240**2)continue
   let color=round(24*clamp(.92-(y-335)/232-dx*.0007))
   ridges[color]+='M'+xy(dx+240,y)+'h.1'
 }
 for(let j=0;j<ridges.length;j++)if(ridges[j])d+=path(ridges[j],'none',mix('#126342','#6BF7A2',j/24),2.48,'stroke-linecap="round"')
 if(!night)d+=path(rim,'none','#70FFB6',1.6)+path('M0 '+(cy-sqrt((R+4)**2-240*240))+' A261 261 0 0 1 480 '+(cy-sqrt((R+4)**2-240*240)),'none','#25734E',.65)
 else d+=path(rim,'none','#439673',1.3)
 return d
}
module.exports={world,project}
