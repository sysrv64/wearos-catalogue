// SPDX-License-Identifier: GPL-3.0-or-later
// Import the supplied concept's geometry and motion unchanged. Sharp is only
// required by its standalone raster/movie CLI; this port uses SVG + Inkscape.
const fs = require('node:fs')
const path = require('node:path')
const {createRequire} = require('node:module')
const original = path.join(__dirname,'concept/Perch.cjs')
const localRequire = createRequire(original)
function req(name) {
  if (name === 'sharp') return () => { throw Error('Original raster CLI only; use INKSCAPE in generate.py') }
  return localRequire(name)
}
const mod={exports:{}}
new Function('require','module','exports','__dirname','__filename',
  fs.readFileSync(original,'utf8')+'\nObject.assign(module.exports,{label,bird,palettes,mix,blade});'
)(req,mod,mod.exports,path.dirname(original),original)
const model=mod.exports
module.exports=model
if(require.main===module){
  const white=Array(5).fill('#ffffff')
  const opts={time:36582,theme:0,animate:true,ambient:0}
  if(process.argv[2]==='--frame'){
    process.stdout.write(model.svg({time:+process.argv[3],theme:+process.argv[4],animate:true,ambient:+process.argv[5]},+process.argv[6]||480))
  } else {
    const plans=Array.from({length:720},(_,i)=>model.choose(i*60))
    if(plans.some(p=>p.fallback)) throw Error('Unexpected fallback plan')
    process.stdout.write(JSON.stringify({
      plans,palettes:model.palettes.map(p=>[...p,model.mix(p[0],p[4],.52),model.mix(p[2],'#A6BA9C',.25)]),
      digits:Object.fromEntries(['12','3','6','9'].map(d=>[d,model.label(d,30,21,30,'#ffffff',-12,'regular')])),
      leafActive:model.frame({time:0,theme:0,animate:false,ambient:0}),
      leafAod:model.frame({time:0,theme:0,animate:false,ambient:1}),
      birdOpen:model.bird(white,0,0,0,0),birdBlink:model.bird(white,0,0,1,0),
      preview:model.svg(opts,480)
    }))
  }
}
