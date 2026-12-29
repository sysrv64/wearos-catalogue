const {svg,story} = require('./Crosslight.cjs')
const assert = require('node:assert/strict')
const sharp = require('sharp')
function check(v){
  assert.doesNotMatch(v,/undefined|NaN|Infinity/)
  for(const [,id] of v.matchAll(/url\(#([a-z]+)\)/g)) assert.ok(v.includes('id="'+id+'"'))
  return v
}
const weekdays='SUN MON TUE WED THU FRI SAT'.split(' ')
const months='JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(' ')
for(let i=0;i<1440;i++){
  const time=60*i, theme=i%3, date=weekdays[i%7]+', '+months[i%12]+' '+(i%28+1)
  const opt={time,theme,date}
  check(svg(opt))
  const a=check(svg({...opt,ambient:1}))
  assert.equal(a,svg({...opt,time:time+59.999,ambient:1}))
}
for(let i=0;i<450;i++)check(svg(story(i/30)))
async function raster(){
  for(const theme of [0,1,2]) for(const ambient of [0,1]){
    const pixels=await sharp(Buffer.from(svg({theme,ambient}))).ensureAlpha().raw().toBuffer()
    assert.equal(pixels[3],0)
    assert.equal(pixels[4*(240*480+240)+3],255)
  }
  console.log('Passed 1,440 minutes, 450 animation frames and six raster states.')
}
raster().catch(e=>{console.error(e);process.exitCode=1})
