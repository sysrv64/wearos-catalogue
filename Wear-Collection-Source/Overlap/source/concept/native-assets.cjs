// SPDX-License-Identifier: GPL-3.0-or-later
const {createCanvas, Path2D}=require('@napi-rs/canvas')
const fs=require('fs'), path=require('path'), {draw,times}=require('./studio.cjs')
const out=process.argv[2], dst=path.join(out,'res/drawable-nodpi');
fs.mkdirSync(dst,{recursive:true})
const S=3, pi=Math.PI
const source=fs.readFileSync(path.join(__dirname,'studio.cjs'),'utf8')
const strokes=Function('return '+source.match(/const strokes = (\[[\s\S]*?\n\])/)[1])()
function canvas(name,w,h,fn){
  let cv=createCanvas(w*S,h*S),c=cv.getContext('2d');c.scale(S,S);fn(c);
  fs.writeFileSync(path.join(dst,name+'.png'),cv.toBuffer('image/png'))
}
function line(c,x,y,u,v,color,w){c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.strokeStyle=color;c.lineWidth=w;c.stroke()}
function circle(c,x,y,r,color){c.beginPath();c.arc(x,y,r,0,2*pi);c.fillStyle=color;c.fill()}
function grad(c,y1,y2,...colors){let g=c.createLinearGradient(0,y1,0,y2);colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g}
for(let a of [0,1]){
  for(let d=0;d<10;d++)canvas('overlap_digit_'+a+'_'+d,80,164,c=>{
    c.translate(8,8);c.strokeStyle='#fff';c.lineJoin='round';c.lineWidth=a?5.3:11.1;c.stroke(new Path2D(strokes[d]))
  });
  canvas('overlap_colon_'+a,31,164,c=>{for(let y of [48,99])circle(c,15.5,y+8,a?5:6.8,'#fff')})
  canvas('overlap_bezel_'+a,480,480,c=>{
    c.translate(240,240);c.lineCap='round'
    for(let i=0;i<120;i++){
      let q=i*pi/60,major=i%10===0,l=major?13:7, r=230
      line(c,Math.sin(q)*r,-Math.cos(q)*r,Math.sin(q)*(r-l),-Math.cos(q)*(r-l),a?(major?'#474d57':'#25292e'):(major?'#a8b3c4':'#47505e'),major?3:2)
    }
  })
}
canvas('overlap_card',336,108,c=>{c.translate(1,1);let p=new Path2D();p.roundRect(0,0,334,106,26);c.fillStyle=grad(c,-2,108,'#20232a','#101217');c.fill(p);c.strokeStyle='#30323b';c.lineWidth=1.15;c.stroke(p)})
const x0=98,x1=382,py=361,span=x1-x0,x=m=>x0+m/1440*span
const curve=(u,d)=>py-45*Math.max(0,Math.sin(pi*Math.min(1,Math.max(0,(u+d-480)/720))))**.86
function graph(name,fn){
  canvas(name,288,60,c=>{c.translate(-96,-307);c.beginPath();c.rect(x0,309,span,60);c.clip();fn(c)})
}
function lobe(c,d,fill,sw){
  let p=new Path2D();for(let k=0;k<=120;k++){let u=480-d+k*6;p.lineTo(x(u),curve(u,d))}
  if(fill){c.fillStyle=grad(c,316,362,'#ffffff'+fill,'#ffffff00');c.fill(p)}
  else{c.strokeStyle='#fff';c.lineWidth=sw;c.stroke(p)}
}
for(let a of [0,1]){
  graph('overlap_grid_'+a,c=>{
    line(c,x0,py,x1,py,a?'#41454d':'#53565c',1.5)
    for(let i=1;i<8;i++)line(c,x(i*180),py-3,x(i*180),py+3,'#898e98',1.2)
  })
  for(let role of ['stroke',...(a?[]:['fill'])]){
    graph('overlap_home_'+a+'_'+role,c=>lobe(c,0,role==='fill'?'ba':null,a?1.6:2.6))
    for(let d of [240,-60,-300,-240]){
      let key=d<0?'m'+(-d):'p'+d
      graph('overlap_peer_'+a+'_'+key+'_'+role,c=>{
        for(let shift of [-1440,0,1440]){
          if(1200-d-shift>=0 && 480-d-shift<=1440)
             lobe(c,d+shift,role==='fill'?'b3':null,a?1.6:2.6)
        }
      })
    }
 
    for(let [season,today,yesterday] of [['spring',-240,-300],['fall',-300,-240]]){
      graph('overlap_peer_'+a+'_'+season+'_'+role,c=>{
        lobe(c,today,role==='fill'?'b3':null,a?1.6:2.6);
        if(1200-yesterday-1440>0)lobe(c,yesterday+1440,role==='fill'?'b3':null,a?1.6:2.6)
      })
    }
  }
}
for(let d of [240,-60,-300,-240]){
  let key=d<0?'m'+(-d):'p'+d,start=Math.max(480,480-d),end=Math.min(1200,1200-d)
  graph('overlap_common_'+key+'_stroke',c=>line(c,x(start),py,x(end),py,'#fff',3.4))
  graph('overlap_common_'+key+'_fill',c=>{
    let p=new Path2D();for(let j=start;j<=end;j+=3)p.lineTo(x(j),Math.max(curve(j,0),curve(j,d)))
    p.lineTo(x(end),Math.max(curve(end,0),curve(end,d)));p.closePath()
    c.fillStyle=grad(c,316,py,'#ffffffbd','#ffffff52');c.fill(p)
  })
}
canvas('overlap_phone',26,26,c=>{c.translate(13,13);c.fillStyle='#fff';c.fill(new Path2D('M-11 -6 Q-12 -10 -7 -11 Q-5 -12 -4 -10 L-1 -5 Q0 -3 -3 -1 L-3 0 Q-2 2 1 4 Q2 5 3 3 L5 1 Q6 0 8 1 L12 4 Q14 6 12 9 Q10 13 6 12 Q-6 9 -11 -6Z'))})
for(let ambient of [0,1]){
  const cv=createCanvas(480,480),ctx=cv.getContext('2d');
  draw(ctx,480,{face:'Overlap',time:times.Overlap,ambient,route:0,weekday:'TUE',date:29,month:'DEC'});
  fs.writeFileSync(path.join(out,ambient?'ambient-concept.png':'active-concept.png'),cv.toBuffer('image/png'))
  if(!ambient) {
    // Keep the source concept fixture ALA; render the actual local label for the picker.
    ctx.clearRect(0,0,480,480);
    draw(ctx,480,{face:'Overlap',time:times.Overlap,ambient,route:0,weekday:'TUE',date:29,month:'DEC',homeLabel:'LOC'});
    fs.writeFileSync(path.join(dst,'preview.png'),cv.toBuffer('image/png'));
  }
}
