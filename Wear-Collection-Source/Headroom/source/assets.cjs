// SPDX-License-Identifier: GPL-3.0-or-later
// Original Headroom geometry, rendered into small, monochrome reusable masks.
const fs = require('node:fs')
const path = require('node:path')
const { palettes, geometry:g } = require('./studio.cjs')
const letters = require('./letters.json')
const out = process.argv[2]
if (!out) throw Error('destination required')
fs.mkdirSync(out, { recursive: true })
const scale = 1
const assets = {}
const save = (name, box, render, luminance=false) => {
  const [x,y,w,h] = box, canvas = g.createCanvas(w*scale,h*scale), c = canvas.getContext('2d')
  c.scale(scale,scale)
  c.translate(-x,-y)
  c.lineCap = 'round'; c.lineJoin = 'round'
  render(c)
  const img = c.getImageData(0,0,w*scale,h*scale)
  // Pixel-white tintable masks; alpha is the authored coverage.
  for(let i=0;i<img.data.length;i+=4) {
    if(luminance) img.data[i+3]=Math.round(img.data[i+3]*img.data[i]/255)
    img.data[i]=255; img.data[i+1]=255; img.data[i+2]=255
  }
  c.setTransform(1,0,0,1,0,0); c.putImageData(img,0,0)
  fs.writeFileSync(path.join(out,name+'.png'),canvas.toBuffer('image/png'))
  assets[name] = {x,y,w,h}
}
const tile = (name,box,coords,outline=false) => save(name,box,c=>{
  if(!outline) return g.tile(c,...coords,'#fff')
  // The original tile edge is 2.4 px wide on each side. Remove actual
  // black fill so the tint filter can recolor only the edge.
  g.tile(c,...coords,'#fff',true)
},outline)
const panelList = [
 ['head',[0,10,480,244],[0,0,480,252,37]],
 ['left',[0,258,180,107],[0,260,178,363,26]],
 ['right',[300,258,180,107],[302,260,480,363,26]],
 ['agenda',[0,369,480,111],[0,371,480,480,20]],
 ['detail',[0,258,480,107],[4,260,476,363,27]],
]
for(const [name,box,coords] of panelList) {
  tile('hr_'+name,box,coords)
  if(!['head','detail'].includes(name)) tile('hr_'+name+'_outline',box,coords,true)
}
for(const name of ['heart','steps','moon','cal','therm','sky']) {
  save('hr_icon_'+name,[0,0,38,38],c=>{
    // Draw authored icon at 32-unit reference size; dark cutouts are
    // made transparent. For sky cutout ensure cloud remains separated.
    g.icon(c,name,19,19,32,'#fff','#000')
  },true)
}
for(const side of ['l','r']) {
  for(let digit=0;digit<10;digit++) for(const outline of [false,true]) {
    save('hr_digit_'+side+digit+(outline?'_outline':''),[0,0,81,108],c=>{
      const [d,[l,b,r,t]]=letters.main[String(digit)]
      const k=Math.min(99/1434,(74 * 352/348)/(r-l))
      const shift=digit===1?(side==='l'?9:-6):0
      c.translate(40.5+shift,54)
      c.scale(k,-99/1434)
      c.translate(-(r+l)/2,-(t+b)/2)
      const shape=new g.Path2D(d)
      if(outline){c.strokeStyle='#fff';c.lineWidth=2.8/k;c.stroke(shape)}
      else{c.fillStyle='#fff';c.fill(shape)}
    })
  }
}
// Deterministic, unique visual fixture from the original approved R2 renderer.
// No fixture values are present in the deployed XML runtime expressions.
const picker=g.createCanvas(480,480), pc=picker.getContext('2d')
g.draw(pc,480,{time:(8*60+17)*60,date:new Date(2026,9,17),
  events:[[8*60+43,9*60+12,'Lens repair','North annex']],
  metrics:{battery:57,steps:4286,heart:71,temp:19}})
fs.writeFileSync(path.join(out,'preview.png'),picker.toBuffer('image/png'))
fs.writeFileSync(path.join(out,'../asset-geometry.json'),JSON.stringify(assets,null,2)+'\n')
