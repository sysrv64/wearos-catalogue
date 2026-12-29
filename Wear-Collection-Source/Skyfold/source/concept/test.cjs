const assert = require('node:assert/strict')
const {createCanvas}=require('@napi-rs/canvas')
const {draw,preload,timeParts,story}=require('./Skyfold.cjs')
function render(options){
 const cv=createCanvas(320,320)
 draw(cv.getContext('2d'),320,options)
 const data=Buffer.from(cv.data())
 assert.equal(data[3],0)
 assert.equal(data[(160*320+160)*4+3],255)
 return data
}
async function test(){
 await preload()
 for(let m=0;m<1440;m++){
  assert.deepEqual(timeParts(m*60),[Math.floor(m/60),m%60])
  assert.deepEqual(timeParts(m*60-1),[Math.floor(((m+1439)%1440)/60),(m+59)%60])
 }
 for(let kind=0;kind<3;kind++){
  const state={ambient:1,kind,time:39540,motion:true}
  const img=render(state)
  assert.ok(img.equals(render({...state,time:39599.999})))
  assert.ok(!img.equals(render({...state,time:39600})))
  for(let forecast of [0,.25,.5,.75,1])render({kind,forecast})
 }
 for(let time of [0,3600,39540,39600]){
  for(let offset of [0,.18,.32,.46,.74])render({time:time+offset,motion:true})
 }
 for(let i=0;i<720;i++){
  const {ambient,forecast}=story(i/48)
  assert.ok(ambient>=0&&ambient<=1&&forecast>=0&&forecast<=1)
 }
 console.log('Passed minute boundaries, sample flips, ambient stability and demo ranges.')
}
test().catch(e=>{console.error(e);process.exitCode=1})
