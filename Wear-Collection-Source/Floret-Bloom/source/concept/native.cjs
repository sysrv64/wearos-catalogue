// SPDX-License-Identifier: GPL-3.0-or-later
// The original MIT geometry is imported unmodified; this adapter emits masks.
const fs = require('fs')
const path = require('path')
const {createCanvas, Path2D} = require('@napi-rs/canvas')
const {draw, bloom, profile} = require('./original-studio.cjs')
const letters = require('./letters.json')
const stage = process.argv[2], out = path.join(stage, 'res/drawable-nodpi')
const prev = path.join(stage, 'previews')
fs.mkdirSync(out,{recursive:true}); fs.mkdirSync(prev,{recursive:true})
const TAU = 2*Math.PI, res = 1440, STEPS = 48, SAMPLES = 40
const palettes = [
 ['#b19afb','#e6deff','#ffea98','#342068'],
 ['#ff88b5','#ffd6e8','#e3fb98','#57173a'],
 ['#64d9ac','#c2ffed','#fff0ad','#0e4434'],
 ['#ffab78','#ffdcc7','#b5f8f1','#742f23'],
]
function save(id,w,h,fn) {
 const cv = createCanvas(w,h), c=cv.getContext('2d')
 c.lineCap='round'; c.lineJoin='round'; fn(c)
 fs.writeFileSync(path.join(out,id+'.png'),cv.toBuffer('image/png'))
}
function outline(c,from,to,t) {
 c.beginPath()
 for(let i=0;i<res;i++){
  const a=i*TAU/res,r=bloom(from,to,t,a)
  const x=sin(a)*r,y=-cos(a)*r
  if(i===0)c.moveTo(x,y);else c.lineTo(x,y)
 }
 c.closePath()
}
const {sin,cos}=Math
for(let n=1;n<=12;n++){
 const from=n===1?12:n-1
 save('bloom_h'+n,332,332,c=>{c.translate(166,166);outline(c,n,n,1);c.fillStyle='white';c.fill()})
 save('bloom_a'+n,332,332,c=>{c.translate(166,166);outline(c,n,n,1);c.strokeStyle='white';c.lineWidth=3.3;c.stroke()})
 for(let i=1;i<STEPS;i++)save('bloom_m'+n+'_'+i,332,332,c=>{
  c.translate(166,166);outline(c,from,n,i/STEPS);c.fillStyle='white';c.fill()
 })
}
function glyph(c,ch,x,y,w,h){
 let [d,[l,b,r,t]]=letters.main[ch]
 c.save();c.translate(x,y);c.scale(w/(r-l),-h/(t-b));c.translate(-(l+r)/2,-(t+b)/2)
 c.fillStyle='white';c.fill(new Path2D(d));c.restore()
}
for(let i of [0,3,6,9]){
 save('bloom_num'+i,80,52,c=>{
  if(i===0){glyph(c,'1',40-19.2,26,24,42);glyph(c,'2',40+12.5,26,34.5,42)}
  else glyph(c,String(i),40,26,37,44)
 })
}
// Separate silhouette masks keep the black outline exactly black under palette changes.
for(const [name,stroke] of [['spark_fill',false],['spark_halo',true]]){
 save(name,50,50,c=>{
  c.translate(25,25);const size=17.5
  c.beginPath();c.moveTo(0,-size)
  for(let j=0;j<4;j++){
   const h=j*Math.PI/2,p=(x,y)=>[size*(x*cos(h)-y*sin(h)),size*(x*sin(h)+y*cos(h))]
   c.bezierCurveTo(...p(.164,-.32),...p(.32,-.164),...p(1,0))
  }
  c.closePath();c.fillStyle='white';c.fill()
  if(stroke){c.strokeStyle='white';c.lineWidth=6.6;c.stroke()}
 })
}
const profiles={}
for(let n=1;n<=12;n++){
 const d=Math.PI/n
 profiles[n]=[
  Array.from({length:SAMPLES+1},(_,i)=>bloom(n,n,1,d*i/SAMPLES)),
  Array.from({length:SAMPLES+1},(_,i)=>bloom(n,n,1,2*d+d*i/SAMPLES))
 ]
}
fs.writeFileSync(path.join(stage,'model.json'),JSON.stringify({steps:STEPS,samples:SAMPLES,profiles}))
// These are original-concept proofs, not a fake watch runtime screenshot.
for(const [name,time,ambient,palette] of [
 ['active',10*3600+9*60+22.5,false,0],['ambient',10*3600+9*60+22.5,true,0],
 ['five',5*3600+34*60+21,false,1],['seven',7*3600+45*60+12,false,2],
 ['hour_edge',6*3600+.5,false,0],['noon_reset',12*3600+1.0,false,0],
 ['one_reset',1*3600+.5,false,0]
]){
 const cv=createCanvas(480,480);draw(cv.getContext('2d'),480,{time,ambient,palette})
 fs.writeFileSync(path.join(prev,name+'.png'),cv.toBuffer('image/png'))
}
fs.copyFileSync(path.join(prev,'active.png'),path.join(out,'preview.png'))
console.log('Emitted',fs.readdirSync(out).length,'source-derived masks and picker preview')
