// SPDX-License-Identifier: GPL-3.0-or-later
// Exact original Pluck paths and cached Doto outlines, split into independently
// tintable native layers. Original MIT study is retained alongside this file.
const {createCanvas, Path2D}=require('@napi-rs/canvas')
const {draw}=require('./studio.cjs')
const letters=require('./letters.json')
const {mkdirSync,writeFileSync}=require('node:fs')
const {join}=require('node:path')
const out=join(process.argv[2],'res','drawable-nodpi')
mkdirSync(out,{recursive:true})
function png(name,w,h,fn){
  const p=createCanvas(w,h),c=p.getContext('2d')
  fn(c)
  writeFileSync(join(out,name+'.png'),p.toBuffer('image/png'))
}
const white='#ffffff',black='#000000',tau=Math.PI*2
function path(c,d,ink,stroke=0){
 const p=new Path2D(d)
 if(stroke){c.strokeStyle=ink;c.lineWidth=stroke;c.stroke(p)}
 else{c.fillStyle=ink;c.fill(p,'evenodd')}
}
function disc(c,x,y,r,color){
 c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,tau);c.fill()
}
const jaw='M2.1 -4 L2.1 -111 L8 -111 Q25 -111 25 -94 L25 0 Q25 15 2.1 16 Z'
const minute='M-9 0 L-9 -150 L0 -163 L9 -150 L9 0Z'
for(const side of [-1,1])for(const ambient of [false,true])for(const base of [false,true]){
 const key='pluck_jaw_'+(side<0?'l':'r')+'_'+(ambient?'a':'i')+'_'+(base?'base':'color')
 png(key,72,140,c=>{
  c.translate(36,119); c.scale(side,1)
  if(base){path(c,jaw,black,6);path(c,jaw,black)}
  else {
   path(c,jaw,white,ambient?2.4:0)
   if(!ambient){
     c.globalCompositeOperation='destination-out'
     for(let i=0;i<2;i++)for(let j=0;j<4;j++)disc(c,9+i*9,-91+j*9.5,2.75,black)
   }
  }
 })
}
for(const ambient of [false,true])for(const base of [false,true]){
 png('pluck_minute_'+(ambient?'a':'i')+'_'+(base?'base':'color'),40,181,c=>{
  c.translate(20,172)
  if(base){path(c,minute,black,8);path(c,minute,black)}
  else path(c,minute,white,ambient?2.3:0)
 })
}
// Plectrum nose: exact silhouette, sampled at 0.25 design-unit extension.
// Maximum spatial error 0.125 unit (well below a native dial pixel).
for(let step=0;step<=56;step++){
 png('pluck_pick_'+step,42,48,c=>{
  c.translate(21,236)
  const end=196+step/4
  c.beginPath()
  c.moveTo(-3,-end-2);c.quadraticCurveTo(0,-end+4,3,-end-2)
  c.lineTo(15,-224);c.quadraticCurveTo(18,-233,8,-233)
  c.lineTo(-8,-233);c.quadraticCurveTo(-18,-233,-15,-224)
  c.closePath();c.fillStyle=white;c.fill()
  c.globalCompositeOperation='destination-out';disc(c,0,-221.5,5.2,black)
 })
}
// Match original Doto optical alignment and tracking exactly, not system fonts.
function letter(c,text,x,y,size){
 const f=letters.dot, items=Array.from(text,ch=>f[ch])
 const start=items[0][1][0],end=items.at(-1),track=42
 const w=items.reduce((s,v)=>s+v[2]+track,0)-track-start-end[2]+end[1][2]
 const ky=size/f.H[1][3], kx=Math.min(500/w,ky)
 c.save();c.translate(x-kx*w/2,y+size/2);c.scale(kx,-ky);c.translate(-start,0)
 c.fillStyle=white
 for(const [d,box,adv] of items){if(d)c.fill(new Path2D(d));c.translate(adv+track,0)}
 c.restore()
}
const days=['SUN','MON','TUE','WED','THU','FRI','SAT']
for(let d=0;d<7;d++){
 png('pluck_week_'+(d+1),100,24,c=>letter(c,days[d],50,12,16))
 for(let day=1;day<=31;day++)
  png('pluck_calendar_'+(d+1)+'_'+day,152,28,c=>letter(c,days[d]+' '+String(day).padStart(2,'0'),76,14,19))
}
for(let day=1;day<=31;day++)
 png('pluck_day_'+day,80,30,c=>letter(c,String(day).padStart(2,'0'),40,15,22))
png('preview',480,480,c=>draw(c,480,{time:10*3600+9*60+19.99,weekday:'TUE',date:29}))
