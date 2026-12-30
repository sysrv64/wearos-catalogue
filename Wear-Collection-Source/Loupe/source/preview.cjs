// Source-derived SVG proofs of the declarative port's settled states. Fixture values
// exactly match the original user's concept (not measurements on a device).
const fs=require('fs'),path=require('path'),cp=require('child_process')
const P=path.resolve(process.argv[2]), D=path.join(P,'previews');fs.mkdirSync(D,{recursive:true})
let src=fs.readFileSync(path.join(P,'source/concept/Loupe.cjs'),'utf8').replace("const sharp = require('sharp')","const sharp = null")
src=src.replace("const letters = require('./letters.json')","const letters = "+fs.readFileSync(path.join(P,'source/concept/letters.json'),'utf8'))
src=src.slice(0,src.indexOf("if (require.main === module)"))
// Measured heart-rate gauge uses a specified display scale 0..120 bpm rather than
// the concept's arbitrary demo progress 0.63. Other reference data unchanged.
src=src.replace("0.63, heart","0.6, heart")
function load(s){const m={exports:{}};new Function('require','module',s)(require,m);return m.exports}
const model=load(src)
function render(name,opts,variant=model){
 const svg=variant.svg(opts,960),tmp=path.join(D,name+'.svg'),png=path.join(D,name+'-960.png')
 fs.writeFileSync(tmp,svg)
 cp.execFileSync('inkscape',[tmp,'--export-type=png','--export-filename='+png],{stdio:'ignore'})
 cp.execFileSync('magick',[png,'-resize','480x480',path.join(D,name+'.png')])
 fs.unlinkSync(tmp)
}
for(const [name,opts] of Object.entries({
 active:{time:36594},ambient:{time:36594,ambient:1},
 ivory:{time:36594,theme:1},'ivory-aod':{time:36594,theme:1,ambient:1},
 mono:{time:36594,theme:2},'mono-aod':{time:36594,theme:2,ambient:1},
 noon:{time:43200},midnight:{time:0},stress:{time:86399},'11-11':{time:11*3600+11*60},'03-15':{time:3*3600+15*60},'noon-aod':{time:43200,ambient:1}
}))render(name,opts)
// Picker-only deterministic demo readings, separate from original QA.
const picker=src.replace(/'84'/g,"'87'").replace(/0\.84/g,'0.87').replace(/'72'/g,"'94'").replace('0.6, heart','0.7833333333333333, heart').replace(/'4°'/g,"'-3°'").replace(/'MON'/g,"'THU'").replace(/'28'/g,"'23'").replace("label('-2'","label('-8'").replace("label('8'","label('4'");
render('active',{time:61890},load(picker));
let missing=src.replace(/'4°'/g,"'--'").replace(/'72'/g,"'--'").replace("0.6, heart","-1, heart").replace("if (dh > 48 && dm > 48 && gap(a, 0) < 12)","if (false)")
missing=missing.replace("d += circle(...pos(a, 33), 6.8, 'black') + circle(...pos(a, 33), 4.8, accent)","if(progress>=0)d += circle(...pos(a, 33), 6.8, 'black') + circle(...pos(a, 33), 4.8, accent)")
render('unavailable',{time:36594},load(missing))
let custom=src.replace("'72', 0.6, heart","'6248', 0.6248, (c)=>path('M0 -9L-4 -2L0 1L-5 9M0 1L5 7M-4 -2L-9 1M0 -9L6 -2', 'none', c,2.5)")
render('steps-selected-fixture',{time:36594},load(custom))
