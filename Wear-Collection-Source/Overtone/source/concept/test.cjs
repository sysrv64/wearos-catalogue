const {draw,pointAt,story}=require('./Overtone.cjs')
const {createCanvas}=require('@napi-rs/canvas')
const assert=require('node:assert/strict')
function render(state){
 const n=180, canvas=createCanvas(n,n)
 draw(canvas.getContext('2d'),n,{detail:14,...state})
 const buf=Buffer.from(canvas.data())
 assert.equal(buf[3],0)
 assert.equal(buf[4*(90*n+90)+3],255)
 return buf
}
for(let i=0;i<=100;i++){
 const [x,y]=pointAt(i/100)
 assert.ok(Math.hypot(x-240,y-240)<190)
 if(i) assert.ok(y<pointAt((i-1)/100)[1])
}
for(let i=0;i<450;i++){
 const {battery,ambient}=story(i/30)
 assert.ok(battery>=0 && battery<=1 && ambient>=0 && ambient<=1)
}
for(let theme=0;theme<3;theme++)for(let battery of [0,.1,.72,1]){
 const state={theme,battery,time:38100}
 render(state)
 const still=render({...state,ambient:1})
 assert.ok(still.equals(render({...state,ambient:1,time:38159.9})))
 assert.ok(!still.equals(render({...state,ambient:1,time:38160})))
}
console.log('Charge trajectory, movie parameter range and ambient states passed.')
