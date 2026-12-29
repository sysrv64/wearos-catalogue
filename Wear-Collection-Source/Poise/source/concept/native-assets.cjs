// SPDX-License-Identifier: GPL-3.0-or-later
// Independent host composition of the generated font, using the WFF row model.
const fs=require('node:fs'),path=require('node:path'),{createCanvas,GlobalFonts}=require('@napi-rs/canvas')
const {nativeLayout}=require('./native-model.cjs'),{code}=require('./native-paths.cjs')
const stage=process.argv[2]
if(!stage)throw Error('Pass an output stage directory')
const drawDir=path.join(stage,'res','drawable-nodpi'),prevDir=path.join(stage,'previews')
fs.mkdirSync(drawDir,{recursive:true});fs.mkdirSync(prevDir,{recursive:true})
if(!GlobalFonts.registerFromPath(path.join(stage,'res','font','poise_drawn.ttf'),'Poise Drawn'))throw Error('Cannot register generated font')
const GW=112,GH=200,PAD=5,W=122,H=210
const original=['#f6f7f9','#ff1931','#606266','#babec2','#df2638']
function render(time,ambient=false,balanced=false,palette=original,px=960){
  const canvas=createCanvas(px,px),c=canvas.getContext('2d'),layout=nativeLayout(time,ambient,balanced)
  c.scale(px/480,px/480); c.beginPath();c.arc(240,240,240,0,Math.PI*2);c.clip();c.fillStyle='#000';c.fillRect(0,0,480,480)
  function paint(k,d,kind,col,x,y,sx,sy,alpha=1){
    c.save();c.translate(x-PAD*sx,y-PAD*sy);c.scale(sx,sy)
    c.globalAlpha=alpha;c.font='210px Poise Drawn';c.textAlign='left';c.textBaseline='alphabetic';c.fillStyle=col
    c.fillText(String.fromCharCode(code(kind,k,d)),0,H);c.restore()
  }
  for(const row of layout.rows){
    let x=row.x; const e=Math.max(0,(row.h-160)/49)
    for(let j=0;j<2;j++){
      const d=Number(row.text[j]),sx=row.sizes[j]/GW,sy=row.h/GH,y=row.y
      const col=palette[row.top&&d===1?(ambient?4:1):(ambient?3:0)]
      if(ambient)paint(row.k,d,'a',col,x,y,sx,sy)
      else{
        if(e>0){
          for(let k=2;k>=1;k--){let dx=(row.top?-1:1)*8*e*k;paint(row.k,d,'f','#000',x+dx,y,sx,sy,Math.min(1,2*e));paint(row.k,d,'e',col,x+dx,y,sx,sy,Math.min(1,2*e))}
          paint(row.k,d,'b','#000',x,y,sx,sy,Math.min(1,2*e))
        }
        paint(row.k,d,'f',col,x,y,sx,sy)
      }
      x+=row.sizes[j]+row.gap
    }
  }
  if(!ambient&&!balanced){
    const y=layout.rows[0].y+layout.rows[0].h+21,x=131+218*layout.f
    c.fillStyle=palette[1];c.fillRect(103,y-1,x-25-103,2);c.fillStyle=palette[2];c.fillRect(x+25,y-1,377-(x+25),2)
    const s=String(Math.floor(layout.sec)).padStart(2,'0'),a=s[0]==='1'?10:16,b=s[1]==='1'?10:16,first=x-(a+b+3)/2
    for(const [d,v,k] of [[s[0],a,first],[s[1],b,first+a+3]])paint(40,+d,'f',palette[1],k,y-11,v/GW,22/GH)
  }
  return canvas
}
const ref=10*3600+48*60
for(const [name,t,a,b] of [['active',ref+5.35,false,false],['ambient',ref+5.35,true,false],['balance',ref+30,false,false],['late',ref+55,false,false],['rollover',ref+60.23,false,false],['still',ref+5.35,false,true]]){
  const img=render(t,a,b);fs.writeFileSync(path.join(prevDir,name+'.png'),img.toBuffer('image/png'))
}
fs.writeFileSync(path.join(drawDir,'preview.png'),render(ref+5.35,false,false,original,480).toBuffer('image/png'))
console.log('Poise independent vector-font previews:',6)
