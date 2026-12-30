// SPDX-License-Identifier: GPL-3.0-or-later
// Asset masks reproduce only the fixed paths of the approved Axial concept.
// All time, reading state, rotation, and motion are native WFF.
const { createCanvas, Path2D } = require('@napi-rs/canvas')
const {draw, profiles, defaults} = require('./studio.cjs')
const fs = require('node:fs')
const path = require('node:path')
const dest = path.join(process.argv[2], 'res', 'drawable-nodpi')
fs.mkdirSync(dest,{recursive:true})
const white='#ffffff', tau=2*Math.PI
const write=(name,w,h,drawMask,scale=2)=>{
 const image=createCanvas(w*scale,h*scale), c=image.getContext('2d')
 c.scale(scale,scale); c.lineCap='round'; c.lineJoin='round';c.fillStyle=white;c.strokeStyle=white
 drawMask(c);fs.writeFileSync(path.join(dest,name+'.png'),image.toBuffer('image/png'))
}
const mask=(name,w,h,d,stroke=0)=>write(name,w,h,c=>{c.translate(w/2,h/2);if(stroke){c.lineWidth=stroke;c.stroke(new Path2D(d))}else c.fill(new Path2D(d))})
write('ax_gate_min',96,80,c=>{c.beginPath();c.roundRect(3,3,90,74,[37,16,16,37]);c.fill()})
write('ax_gate_sec',164,80,c=>{c.beginPath();c.roundRect(3,3,158,74,[37,24,24,37]);c.fill()})
write('ax_gate_short',94,72,c=>{c.lineWidth=3.2;c.beginPath();c.roundRect(2.5,3,89,66,33);c.stroke()})
write('ax_gate_edge',170,80,c=>{c.translate(-63,40);c.lineWidth=3.2;c.stroke(new Path2D('M231 -25H184C160 -25 163 -37 136 -37H108A37 37 0 1 0 108 37H136C163 37 160 25 184 25H231'))})
write('ax_gate_outline',166,76,c=>{c.translate(-68,38);c.lineWidth=3.1;c.stroke(new Path2D('M232 -34H106 A34 34 0 0 0 106 34H232'))})
write('ax_zero',24,24,c=>{c.translate(12,12);c.fill(new Path2D('M-8 0 Q-8 -2 -3 -5L4 -8Q9 -9 9 -4V4Q9 9 4 8L-3 5Q-8 2 -8 0Z')); c.globalCompositeOperation='destination-out';c.beginPath();c.arc(3,0,2.6,0,tau);c.fill()})
mask('ax_heart',32,32,'M0 13.4C-1.65 13.4 -14.8 3.6 -14.8 -4.3C-14.8 -13 -5 -16 0 -9.6C5 -16 14.8 -13 14.8 -4.3C14.8 3.6 1.65 13.4 0 13.4Z')
write('ax_steps',32,32,c=>{c.translate(16,16);c.rotate(.32);c.fill(new Path2D('M-12 -3C-13.6 -7 -13.8 -15 -8.2 -15C-3.7 -15 -1.3 -7.4 -2.2 -3.7L-3.2 0L-11.4 0Z M-11.5 2.6L-3 2.6L-3.3 5Q-3.8 8.7 -7.2 8.7Q-11.5 8.7 -11.5 5Z M3.5 7C1 3 1.4 -8 7.4 -8C13.1 -8 13.5 0 12 4L11 7Z M3.5 9.4H11Q11.7 16 7.4 16Q3 16 3.5 9.4Z'))})
write('ax_battery',36,32,c=>{c.translate(18,16);c.lineWidth=2.8;c.beginPath();c.roundRect(-15,-9.3,27,18.6,4.3);c.stroke();c.beginPath();c.moveTo(16,-2.6);c.lineTo(16,2.6);c.stroke()})
write('ax_sky',40,32,c=>{c.translate(20,16);c.save();c.translate(6,-6);c.beginPath();c.arc(0,0,6.4,0,tau);c.fill();c.lineWidth=2.4;for(let i=0;i<8;i++){c.beginPath();c.moveTo(0,-9.9);c.lineTo(0,-12.3);c.stroke();c.rotate(Math.PI/4)}c.restore();const d=new Path2D('M-10 13C-19 13 -20 1 -11 0C-9 -9 5 -10 7 1C16 0 16 13 8 13Z');c.globalCompositeOperation='destination-out';c.lineWidth=4.6;c.stroke(d);c.globalCompositeOperation='source-over';c.fill(d)})
write('ax_cal',32,32,c=>{c.translate(16,16);c.beginPath();c.roundRect(-13,-11,26,25,5);c.fill();c.lineWidth=3.4;for(const x of [-6,6]){c.beginPath();c.moveTo(x,-10);c.lineTo(x,-14);c.stroke()}c.globalCompositeOperation='destination-out';c.lineWidth=2.5;c.beginPath();c.moveTo(-9,-4);c.lineTo(9,-4);c.stroke();for(const x of [-6,0,6]){c.beginPath();c.arc(x,3,1.8,0,tau);c.fill()}})
mask('ax_check',32,32,'M-11 1L-4 8L11 -8',4)
// Exact original model fixture. All sample data is excluded from deployed runtime.
const proof=(name,n,profile)=>{const c=createCanvas(n,n);draw(c.getContext('2d'),n,{...defaults,...profile,time:12*3600+45*60+14,date:new Date(2026,11,30)});fs.writeFileSync(path.join(dest,name+'.png'),c.toBuffer('image/png'))}
proof('preview',480,profiles[0])
// Flavor previews are rendered by the native editor; deprecated icon assets omitted.
// These are reusable uncolored geometric masks, not motion frames. Native WFF
// performs their rotation, palette tint, and independent label counterrotation.
const modes=['plain','rich','compact']
for(const outer of [true,false]) for(const mode of modes){
 const edge=outer?229:mode==='plain'?159:142
 const r=outer?(mode==='compact'?213:mode==='rich'?198:194):mode==='plain'?120:108
 for(const major of [true,false]){
   write('ax_marks_'+(outer?'outer':'inner')+'_'+mode+'_'+(major?'major':'minor'),480,480,c=>{
      c.translate(240,240)
      c.globalAlpha=major?.81:.46;c.lineWidth=major?3.9:2.7
      const len=(major?12:6)-(outer&&mode==='rich'?(major?2:1):0)
      for(let j=0;j<60;j++){if((j%5===0)!==major)continue
        const a=-j*Math.PI/30;c.beginPath();c.moveTo(edge*Math.cos(a),edge*Math.sin(a));c.lineTo((edge-len)*Math.cos(a),(edge-len)*Math.sin(a));c.stroke()
      }
   },1)
 }
 // A local, stationary fade around the reading aperture. This is a static
 // spatial attenuation at a dial coordinate, not a time-source expression.
 // Radial tick/label regions are separated; only the nearby edge is drawn.
 write('ax_aperture_'+(outer?'outer':'inner')+'_'+mode,160,180,c=>{
   const data=c.createImageData(320,360)
   const ramp=(x,a,b)=>{const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t)}
   for(let y=0;y<360;y++)for(let x=0;x<320;x++){
     const X=80+x/2,Y=-90+y/2,rad=Math.hypot(X,Y),ang=Math.abs(Math.atan2(Y,X))
     // Use the tick fade near the rim and the label fade in their annulus.
     const t=1-ramp(ang*edge,43,55)
     const span=Math.max(4, Math.abs(edge-r)/2)
     const v=ramp(rad,r+span-3,r+span+3)
     let fade=t*v
     if(rad<r-26 || rad>edge+5)fade=0
     // Bound at the crop edges to prevent hard black clipping.
     data.data[(y*320+x)*4+3]=Math.round(fade*255)
   }
   c.putImageData(data,0,0)
 })
}
for(const major of [true,false])write('ax_compact_'+(major?'major':'minor'),480,480,c=>{
 c.translate(240,240);c.globalAlpha=major?1:.78
 const r=major?229:213
 for(let j=0;j<60;j++){if((j%5===0)!==major)continue
   const a=-j*Math.PI/30;c.beginPath();c.arc(r*Math.cos(a),r*Math.sin(a),major?2:2.25,0,tau);c.fill()
 }
},1)
