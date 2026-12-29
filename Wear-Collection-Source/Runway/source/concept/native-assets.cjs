// SPDX-License-Identifier: GPL-3.0-or-later
// Assets from original MIT concept's perspective renderer, no clock frames.
const {createCanvas}=require('@napi-rs/canvas')
const {draw, native:n, interval, stamp}=require('./studio.cjs')
const fs=require('node:fs'), path=require('node:path')
const out=process.argv[2], assets=path.join(out,'res','drawable-nodpi'), proofs=path.join(out,'previews')
fs.mkdirSync(assets,{recursive:true});fs.mkdirSync(proofs,{recursive:true})
const white='#ffffff', lime='#d6ff42', ice='#62f6ef', Rate=3
const z=1/(1+20/4.85), a=1-z, vy=286+144*z
const vx=t=>240+(Math.sin(a*1.73*Math.PI-.18)-Math.sin(-.18))*101*a+Math.sin(t*2*Math.PI/30+.35)*146*a*(1-a)
function canvas(w,h,fn){const cv=createCanvas(w,h);fn(cv.getContext('2d'));return cv}
function png(name,w,h,fn){const cv=canvas(w,h,fn);fs.writeFileSync(path.join(assets,name+'.png'),cv.toBuffer('image/png'));return cv}
function circle(c){c.beginPath();c.arc(240,240,240,0,Math.PI*2);c.clip()}
for (let go of [false,true]) png('runway_sky_'+(+go),480,480,c=>{circle(c);n.flares(c,go)})
const canonicalFrame=f=>f>=95&&f<=117?f-90:f
const bounds={}
for (let f=0;f<90*Rate;f++) if(canonicalFrame(f)===f) {
  const track=canvas(480,480,c=>{circle(c);n.road(c,f/Rate,'track')})
  const px=track.data();let x0=480,y0=480,x1=0,y1=0
  for(let y=0;y<480;y++)for(let x=0;x<480;x++)if(px[(y*480+x)*4+3]){
    x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)
  }
  const bb=[x0,y0,x1-x0+1,y1-y0+1];bounds[f]=bb
  png('runway_road_'+f,bb[2],bb[3],c=>c.drawImage(track,-x0,-y0))
}
fs.mkdirSync(path.join(out,'source'),{recursive:true})
fs.writeFileSync(path.join(out,'source','road-bounds.json'),JSON.stringify(bounds,null,2)+'\n')
png('runway_terrain',680,240,c=>{c.translate(100,-240);n.road(c,20,'terrain',240)})
for(let g of [0,1]) {
  const t=g?20:80
  png('runway_halo_'+g,324,324,c=>{c.translate(-78,-152);n.road(c,t,'halo',240)})
  png('runway_foreground_'+g,480,70,c=>{c.translate(0,-410);n.road(c,t,'foreground')})
  png('runway_pulse_'+g,320,210,c=>{c.translate(-80,-270);n.road(c,g?0:60,'pulse')})
}
// Nine RGB-interpolated source horizon states are shared across both interval phases.
for(let i=0;i<=8;i++){
  const rgb=(k)=>[1,3,5].map(j=>parseInt(k.slice(j,j+2),16))
  const color='#'+rgb(lime).map((v,j)=>Math.round(v+(rgb(ice)[j]-v)*i/8).toString(16).padStart(2,'0')).join('')
  png('runway_horizon_'+i,222,150,c=>{c.translate(-129,-239);n.road(c,20,'horizon',240,color)})
  png('runway_band_'+i,1,24,c=>{c.translate(0,-308);n.road(c,20,'horizon_band',240,color)})
}
for (let ambient of [false,true]) for (let inner of [false,true]) for(let i=0;i<10;i++)
 png('runway_num_'+(+ambient)+'_'+(+inner)+'_'+i,96,210,c=>{
   c.translate(48,105);c.scale(.947,inner?.975:.83);c.lineJoin='round';c.lineCap='butt'
   c.strokeStyle=white;c.lineWidth=ambient?6:16.5;c.stroke(n.athletic[i])
 })
for(let go of [false,true]) {
 png('runway_athlete_'+(+go),52,46,c=>{c.translate(26,23);n.athlete(c,go,white)})
 png('runway_label_'+(+go),72,26,c=>n.lettering(c,go?'RUN':'WALK',36,13,16.5,white,{track:45,face:'strong',width:65}))
}
for(let s=1;s<=60;s++)png('runway_count_'+s,84,28,c=>n.lettering(c,n.two(Math.floor(s/60))+':'+n.two(s%60),42,14,18,white,{track:10,face:'strong',width:76}))
for(let d=0;d<7;d++)for(let j=1;j<=31;j++)
 png('runway_date_'+(d+1)+'_'+j,132,26,c=>n.lettering(c,n.days[d]+' '+n.two(j),66,13,16,white,{track:55}))
png('runway_ambient_road',236,106,c=>{
 c.translate(-122,-326)
 for(const d of [-1,1])n.svg(c,d<0?'M132 422 Q202 334 234 335':'M348 422 Q259 335 234 335','#3c503b',2.5)
 n.svg(c,'M222 394 L240 384 258 394','#9aaf62',5)
})
// Compose from the very assets encoded into native WFF (not original still).
const {loadImage}=require('@napi-rs/canvas')
async function proof(time,ambient,date,name){
 const cv=createCanvas(480,480),c=cv.getContext('2d');circle(c);c.fillStyle='#000000';c.fillRect(0,0,480,480)
 const cache=new Map()
 async function put(name,x,y,w,h,ink=null,alpha=1){
   let p=cache.get(name);if(!p){p=await loadImage(path.join(assets,name+'.png'));cache.set(name,p)}
   if(ink){const q=canvas(p.width,p.height,z=>{z.drawImage(p,0,0);z.globalCompositeOperation='source-in';z.fillStyle=ink;z.fillRect(0,0,p.width,p.height)});p=q}
   c.save();c.globalAlpha=alpha;c.drawImage(p,x,y,w,h);c.restore()
 }
 const it=interval(time), go=+it.go, accent=it.accent, a=n.ramp(it.age,0,.72)
 if(!ambient){
   if(a<1)await put('runway_sky_'+(1-go),0,0,480,480,null,1)
   if(a>0)await put('runway_sky_'+go,0,0,480,480,null,a)
   const fi=Math.floor((((time%90)+90)%90)*Rate), t=fi/Rate, rt=interval(t), shift=vx(t)-240
   const cf=canonicalFrame(fi), [x0,y0,w,h]=bounds[cf], hue=Math.round((rt.go?1-n.ramp(rt.remain,10,21):n.ramp(rt.remain,10,21))*8)
   await put('runway_terrain',-100+shift,240,680,240)
   await put('runway_halo_'+go,78+shift,152,324,324)
   await put('runway_road_'+cf,x0,y0,w,h)
   await put('runway_band_'+hue,0,308,480,24)
   await put('runway_horizon_'+hue,129+shift,239,222,150)
   await put('runway_foreground_'+go,0,410,480,70)
   await put('runway_pulse_'+go,80,270,320,210,null,1-n.ramp(rt.age,0,.68))
   await put('runway_athlete_'+go,138,51,52,46,accent)
   await put('runway_label_'+go,188,62,72,26,'#edfae8')
   await put('runway_count_'+Math.ceil(it.remain),262,61,84,28,accent)
 }
 for(let i=0;i<4;i++)await put('runway_num_'+(+ambient)+'_'+(+(i===1||i===2))+'_'+stamp(time)[i],[101,186,294,379][i]-48,97,96,210,ambient?'#aab9b4':'#f5ffec')
 for(let k of [-1,1])n.disc(c,240,202+k*22,7,ambient?'#819279':accent)
 if(ambient){
   await put('runway_date_'+(date.getDay()+1)+'_'+date.getDate(),174,62,132,26,'#8c9a8b')
   await put('runway_ambient_road',122,326,236,106)
 }
 fs.writeFileSync(path.join(proofs,name+'.png'),cv.toBuffer('image/png'))
 const source=canvas(480,480,q=>draw(q,480,{face:'Runway',time,ambient,date}));fs.writeFileSync(path.join(proofs,name+'-original.png'),source.toBuffer('image/png'))
 if(name==='active')fs.writeFileSync(path.join(assets,'preview.png'),cv.toBuffer('image/png'))
}
(async()=>{const t=9*3600+27*60+53,date=new Date(2026,11,29);await proof(t,false,date,'active');await proof(t,true,date,'ambient');await proof(t+7,false,date,'gate');await proof(t+8,false,date,'walk');await proof(t+36,false,date,'return')})().catch(e=>{console.error(e);process.exitCode=1})
