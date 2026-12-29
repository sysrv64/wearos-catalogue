// SPDX-License-Identifier: GPL-3.0-or-later
// Exact original measured paths, split into independently tintable WFF masks.
// Eight samples a second; each crop is tight to bound decompressed memory.
const fs=require('node:fs'), path=require('node:path');
const {createCanvas}=require('@napi-rs/canvas');
const {letters,stroke,segment,draw}=require('./studio.cjs');
const output=process.argv[2], dir=path.join(output,'res','drawable-nodpi');
fs.mkdirSync(dir,{recursive:true});
const manifest={}, RATE=8, N=15*RATE, SCALE=.944;
const W='#fff',B='#000'; 
const newCanvas=()=>createCanvas(480,480);
function make(name,paint,keep=false){
 const canvas=newCanvas(), c=canvas.getContext('2d');paint(c);
 const data=c.getImageData(0,0,480,480).data;
 let l=480,t=480,r=-1,b=-1;
 for(let y=0;y<480;y++)for(let x=0;x<480;x++)if(data[(y*480+x)*4+3]){
  l=Math.min(x,l);t=Math.min(y,t);r=Math.max(x,r);b=Math.max(y,b);
 }
 if(r<0)return null;
 if(keep){l=0;t=0;r=b=479}else{l=Math.max(0,l-1);t=Math.max(0,t-1);r=Math.min(479,r+1);b=Math.min(479,b+1)}
 const w=r-l+1,h=b-t+1, masked=createCanvas(w,h);
 masked.getContext('2d').drawImage(canvas,-l,-t);
 fs.writeFileSync(path.join(dir,name+'.png'),masked.toBuffer('image/png'));
 manifest[name]=[l,t,w,h];return name;
}
function scaled(c,fn){c.save();c.translate(240,240);c.scale(SCALE,SCALE);c.translate(-240,-240);c.lineCap='butt';c.lineJoin='round';fn();c.restore()}
function ends(c,g,i,predicate,col,gutter){
 for(const s of g.strokes)for(const a of [s.lines[0],s.lines.at(-1)]){
  const start=a===s.lines[0];if(i>1&&!start)continue;
  if(!predicate(start?a.start:a.stop-.00001))continue;
  const x=start?a.x:a.u,y=start?a.y:a.v,dx=(a.u-a.x)/a.size,dy=(a.v-a.y)/a.size;
  segment(c,x-dy*10,y+dx*10,x+dy*10,y-dx*10,gutter,col);
 }
}
for(let i=0;i<4;i++){
 const g=letters[i];
 for(const [suffix,gutter] of [['active',2],['ambient',1.7]]){
  make('ink_outline_'+i+'_'+suffix,c=>scaled(c,()=>{
   stroke(c,g,20,W);
   c.globalCompositeOperation='destination-out';stroke(c,g,20-2*gutter,B);
   c.globalCompositeOperation='source-over';ends(c,g,i,()=>true,W,gutter);
  }));
 }
 function fill(c,f,erase){
  const lo=erase?f:0,hi=erase?1:f;
  if(hi>lo)stroke(c,g,20,W,hi,lo);
  ends(c,g,i,d=>erase!==(d<f*g.len),W,2);
 }
 make('ink_full_'+i,c=>scaled(c,()=>fill(c,1,false)));
 for(let k=0;k<N;k++){
  const f=k/N; // bounded to current quarter; no interpolation through pen lifts
  // Erase frame zero is pixel/dimension-identical to the full mask.
  // Reuse the full resource at the original integer crop coordinates.
  for(const erase of [false,true]) {
   if(erase&&k===0)continue;
   make('ink_'+(erase?'erase':'write')+'_'+i+'_'+k,c=>scaled(c,()=>fill(c,f,erase)));
  }
  make('ink_nib_'+i+'_'+k,c=>scaled(c,()=>{
   const at=g.strokes.find(s=>s.stop>=f*g.len);
   stroke(c,g,20.4,W,Math.min(at.stop/g.len,f+4.9/g.len),Math.max(at.start/g.len,f-4.9/g.len))
  }));
 }
}
// Original taper and rounded tip, exact independent black halo and tintable fill.
for(const h of [false,true])for(const base of [true,false]){
 make('ink_hand_'+(h?'hour':'min')+'_'+(base?'halo':'fill'),c=>{
  c.translate(240,240);const length=h?132:204,wide=h?16:10,r=wide/2;
  c.beginPath();c.moveTo(-r,0);c.lineTo(-r*.79,-length+4);
  c.quadraticCurveTo(-r*.79,-length,-r*.79+3,-length);
  c.lineTo(r*.79-3,-length);c.quadraticCurveTo(r*.79,-length,r*.79,-length+4);
  c.lineTo(r,0);c.closePath();
  if(base){c.lineWidth=6;c.strokeStyle=B;c.stroke();c.fillStyle=B}else c.fillStyle=W;
  c.fill();
 })
}
make('ink_ticks_minor',c=>{for(let i=1;i<60;i++){if(i%5===0)continue;const a=i*Math.PI/30,dx=Math.sin(a),dy=-Math.cos(a);segment(c,240+226*dx,240+226*dy,240+233*dx,240+233*dy,2,W)}});
make('ink_ticks_major',c=>{for(let i=0;i<60;i+=5){const a=i*Math.PI/30,dx=Math.sin(a),dy=-Math.cos(a);segment(c,240+220*dx,240+220*dy,240+233*dx,240+233*dy,3,W)}});
// Picker reference is the same authored geometry/time and exactly sample-aligned.
make('preview',c=>draw(c,480,{time:10*3600+8*60+37}),true);
fs.writeFileSync(path.join(output,'layout.json'),JSON.stringify(manifest,null,2)+'\n');
console.log('Ink:',Object.keys(manifest).length,'assets',Object.values(manifest).reduce((s,[x,y,w,h])=>s+4*w*h,0),'RGBA bytes');
