const {createCanvas}=require('@napi-rs/canvas')
const {times,draw,story,shared}=require('./studio.cjs')
const assert=require('node:assert/strict')
const inHours=m=>(m+1440)%1440>=480&&(m+1440)%1440<1200
for(const shift of [240,-60,-300,-240]){
 const both=m=>inHours(m)&&inHours(m+shift)
 for(let m=0;m<1440;m++){
 const state=shared(60*m,0,shift)
 assert.equal(state.active,both(m))
 let count=1
 while(count<1440&&both(m+count)===both(m))count++
 assert.equal(state.left,count)
 }
}
console.log('Passed every minute of all four example offsets.')
assert.equal(shared(times.Overlap).left,351)
const cv=createCanvas(240,240)
function frame(state){
 draw(cv.getContext('2d'),240,state)
 return Buffer.from(cv.data())
}
for(const face of Object.keys(times)){
 for(const rect of [true,false])for(const time of [0,40560,36540,43200,73440,86340]){
 const state={face,time,rect,ambient:1}
 assert(frame(state).equals(frame({...state,time:time+59.98})))
 assert(!frame({...state,ambient:0}).equals(frame({...state,time:time+1,ambient:0})))
 }
 for(const ambient of [0,1]){
 const bytes=frame({face,ambient})
 let sum=0
 for(let i=0;i<bytes.length;i+=4){
 const d=Math.hypot((i/4)%240-119.5,Math.floor(i/960)-119.5)
 if(d<118)assert.equal(bytes[i+3],255)
 if(d>121)assert.equal(bytes[i+3],0)
 sum+=(bytes[i]+bytes[i+1]+bytes[i+2])/765
 }
 console.log(face,ambient?'ambient':'active', 'mean RGB', (100*sum/(Math.PI*120*120)).toFixed(2)+'%')
 }
 for(let i=0;i<900;i++){
 const state=story(face,i/60)
 assert(state.time>=0&&state.time<86400&&state.ambient>=0&&state.ambient<=1)
 }
}
