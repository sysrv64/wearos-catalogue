// SPDX-License-Identifier: GPL-3.0-or-later
const assert=require('node:assert/strict'),{nativeLayout,master}=require('./native-model.cjs'),original=require('./studio.cjs')
let samples=0,maxError=0,maxCorrection=0,maxRadius=0,ambientCount=0
function test(t,ambient=false,balanced=false){
  const r=nativeLayout(t,ambient,balanced)
  const old=original.layout(balanced?Math.floor(t/60)*60+30:t,ambient)
  for(let i=0;i<2;i++){
    const row=r.rows[i],prior=old.rows[i],h=row.h
    assert.equal(h,prior.h);assert.equal(row.y,prior.y);assert.equal(row.text,prior.text)
    const actual=original.printed(row,row.text,row.i)
    const err=Math.abs(actual-row.target)/Math.max(1,row.target)
    maxError=Math.max(maxError,err);assert.ok(err<1e-12)
    maxCorrection=Math.max(maxCorrection,Math.abs(row.correction-1))
    assert.ok(Math.abs(row.correction-1)<.06)
    const e=ambient?0:Math.max(0,(h-160)/49)
    const dx=(row.top?-1:1)*16*e
    let gx=row.x
    for(let j=0;j<2;j++){
      let w=row.sizes[j],d=+row.text[j],k=Math.min(14,Math.floor(row.i)),u=row.i-k,a=master[d].m[k].points,b=master[d].m[k+1].points
      // Every quadratic lies inside its control polygon. Add the scaled
      // stroke radius and font quantization margin to bound each path.
      for(let q=0;q<a.length;q+=2){
        let x=gx+(a[q]*(1-u)+b[q]*u)*w,y=row.y+(a[q+1]*(1-u)+b[q+1]*u)*h
        let scale=Math.max(w/112,h/200)
        let rad=Math.hypot(x-240,y-240)+(ambient?1.75:e>0?3:0)*scale+.2
        if(e>0)rad=Math.max(rad,Math.hypot(x+dx-240,y-240)+scale+.2)
        maxRadius=Math.max(maxRadius,rad)
      }
      gx+=w+row.gap
    }
    assert.ok(maxRadius<240,'Glyph or echo exceeds circular face')
    // Data slot is at y20..50, every glyph starts y59 or lower.
    assert.ok(row.y>=59&&row.y-4>=55)
  }
  if(ambient||balanced)assert.equal(r.rows[0].h,r.rows[1].h)
  if(ambient)ambientCount++;samples++
}
for(let t=0;t<86400;t++)test(t)
for(let t=0;t<86400;t+=60){
  test(t,true)
  for(let dt of [.01,.08,.16,.24,.32,.40,.48,.54,59.999])test(t+dt)
  test(t+13.27,false,true)
}
console.log(JSON.stringify({samples,ambientCount,maxError,maxCorrection,maxRadius},null,2))
