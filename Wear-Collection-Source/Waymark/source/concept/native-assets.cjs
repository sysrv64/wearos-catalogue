// SPDX-License-Identifier: GPL-3.0-or-later
// Original icon geometry and art renderer are retained in studio.cjs (MIT).
const fs = require('node:fs')
const path = require('node:path')
const {createCanvas} = require('@napi-rs/canvas')
const {draw, sign, mark} = require('./studio.cjs')
const root = path.resolve(process.argv[2])
const dest = path.join(root, 'res/drawable-nodpi')
fs.mkdirSync(dest, {recursive:true})

function mask(name, paint) {
  const n = 120, canvas = createCanvas(n,n), c = canvas.getContext('2d')
  c.translate(n/2,n/2); c.scale(n/40,n/40)
  c.lineCap='round'; c.lineJoin='round'
  paint(c)
  c.setTransform(1,0,0,1,0,0)
  const img = c.getImageData(0,0,n,n)
  for(let i=0;i<img.data.length;i+=4) {
    img.data[i+3] = Math.round(img.data[i+3]*img.data[i]/255)
    img.data[i] = img.data[i+1] = img.data[i+2] = 255
  }
  c.putImageData(img,0,0)
  fs.writeFileSync(path.join(dest,name+'.png'),canvas.toBuffer('image/png'))
}
for(const name of ['heart','steps','fire','watch','phone','sun','moon','climb','sunset','walk','time','meet','pin','sky','therm'])
  mask('icon_'+name,c=>sign(c,name,0,0,32,'#ffffff','#000000'))
mask('arrow_main',c=>{
  c.scale(.54,.54)
  mark(c,'M-2 -28Q0 -33 2 -28L23 18Q24 23 19 21L0 13L-19 21Q-24 23 -23 18Z','#ffffff')
})
mask('arrow_shadow',c=>{
  c.scale(.54,.54)
  mark(c,'M0 -30L0 13L19 21Q24 23 23 18L2 -28Q1 -30 0 -30Z','#ffffff')
})
// Shape is drawn from the original R2 path, not a flattened screenshot.
const hex = 'M-14 -62Q0 -68 14 -62L48 -45 Q62 -38 62 -21 V21Q62 38 48 45L14 62Q0 68 -14 62L-48 45Q-62 38 -62 21V-21Q-62 -38 -48 -45Z';
mask('hex_fill',c=>{c.scale(0.275,0.275);mark(c,hex,'#ffffff')})
mask('hex_outline',c=>{c.scale(0.275,0.275);mark(c,hex,'#ffffff',2.8)})
mask('pulse_line',c=>{c.scale(.435,.435);mark(c,'M-40 0 H-23 Q-20 0 -18 -3 T-13 0 H-7 L-2 -10 L4 9 L10 -2 Q13 -6 17 -2 L21 0 H40','#ffffff',3.4)})
mask('chevron',c=>{c.scale(3,3);mark(c,'M-2 -4 L2 0 L-2 4','#ffffff',3.1)})
// Explicit authoring fixture only. Runtime XML never embeds sample readings.
const fixture = {time:16*3600+37*60,date:'2026-12-30T16:37:00',event:17*60+12,walk:19,
  place:'Maple Hall',watch:63,phone:71,heart:78,steps:6458,kcal:1781,temp:12,
  bearing:-26,km:1.4,distance:4.9,active:42,floors:7,sunset:17*60+51,pulse:false}
for(const [name,state] of [['preview',fixture], ['proof_daily',{...fixture,daily:true}], ['proof_aod',{...fixture,ambient:true}]]) {
 const cn=createCanvas(480,480); draw(cn.getContext('2d'),480,state)
 const folder = name==='preview'?dest:path.join(root,'previews')
 fs.mkdirSync(folder,{recursive:true})
 fs.writeFileSync(path.join(folder,name+'.png'),cn.toBuffer('image/png'))
}
