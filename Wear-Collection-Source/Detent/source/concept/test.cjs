const {draw,drive,story}=require('./Detent.cjs')
const {createCanvas}=require('@napi-rs/canvas')
const assert=require('node:assert/strict')
for(let second=0;second<86400;second++){
 const s=drive(second)
 assert.equal(s.step,second%60)
 assert.equal(s.lift,0)
 assert.equal(drive(second+.995).step,(second+1)%60)
}
let prev=0
for(let i=0;i<=1000;i++){
 const {lift,train,beat}=drive(i/1000)
 assert.ok(train>=prev && train<=1)
 assert.ok(lift>=0 && lift<=1 && Math.abs(beat)<=72)
 if(train>0&&train<1)assert.equal(lift,1)
 prev=train
}
for(let i=0;i<900;i++){
 const {time,ambient,zoom}=story(i/60)
 assert.ok(Number.isFinite(time) && ambient>=0 && ambient<=1 && zoom>=0 && zoom<=1)
}
const canvas=createCanvas(240,240)
function raster(state){
 draw(canvas.getContext('2d'),240,state)
 const data=Buffer.from(canvas.data())
 assert.equal(data[3],0)
 assert.equal(data[(120*240+120)*4+3],255)
 return data
}
for(let theme=0;theme<3;theme++){
 for(let t of [0,60,3600,36540,43200,86340]){
  const opt={theme,ambient:1,time:t}
  assert.deepEqual(raster(opt),raster({...opt,time:t+59.99}))
 }
 for(let t of [0,29.78,29.9,30,59.98])raster({theme,time:t})
}
console.log('Passed 86400 seconds, drive timing, 900 movie states and sampled ambient and active raster checks.')
