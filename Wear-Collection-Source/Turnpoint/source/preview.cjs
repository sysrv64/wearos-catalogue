// Host source-equivalent fixtures, not real device screenshots. No npm dependencies.
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process')
const P=path.resolve(process.argv[2]), D=path.join(P,'previews');fs.mkdirSync(D,{recursive:true})
let src=fs.readFileSync(path.join(P,'source/concept/Turnpoint.cjs'),'utf8')
 .replace("const sharp = require('sharp')","const sharp = null")
 .replace("const letters = require('./letters.json')","const letters = "+fs.readFileSync(path.join(P,'source/concept/letters.json'),'utf8'))
 .split('if (require.main === module)')[0]
function model(s){let m={exports:{}};new Function('require','module',s)(require,m);return m.exports}
const m=model(src)
function render(name,opt,variant=m) {
 const svg=variant.svg(opt,960),f=path.join(D,name+'.svg')
 const png=path.join(D,name+'-960.png')
 fs.writeFileSync(f,svg);cp.execFileSync('inkscape',[f,'--export-type=png','--export-filename='+png],{stdio:'ignore'})
 cp.execFileSync('magick',[png,'-resize','480x480',path.join(D,name+'.png')]);fs.unlinkSync(f)
}
const fixtures={active:{},ambient:{ambient:1},ivory:{theme:1},'ivory-aod':{theme:1,ambient:1},mono:{theme:2},'mono-aod':{theme:2,ambient:1},turn:{time:35520,signal:1},return:{time:36000},home:{time:36900},midnight:{time:86400,plan:{start:85800,by:88200}},'early-turn':{time:34920,plan:{start:34140,by:36900,turned:34800}},'long-plan':{time:36300,plan:{start:34500,by:38100}}}
// Neutral picker: no departure time, route arrow, READY claim, ETA, or
// fake navigation progress. HR is explicitly unavailable; battery is a
// fixed illustrative system-reading fixture, not a connected-phone value.
const neutralSource=src
 .replace("const { now, end, goal, offset, eta, countdown, back, arrived } = trip(time, plan)","const now=0,end=0,goal=0,offset=-time/10,eta=0,countdown=0,back=false,arrived=false")
 .replace("if (hot > 0 && i > 1 && i < 59)","if (false)")
 .replace(" + arc(145, now, end, ice, 5 - 2 * ambient)","")
 .replace("if (goal - end > 0.08)","if (false)")
 .replace("s +=\n    alpha(hot, circle(...pos(goal, 217), 14, lilac)) +\n    move(...pos(goal, 217), scale(0.78, 0.78, flag(mix('#121327', lilac, ambient))))","")
 .replace("s += needle(end, lilac, 17, true) + needle(now, ice, 8 - 3 * ambient, false)","s += needle(now, ice, 8 - 3 * ambient, false)")
 .replace("if (compact < 1) {","if (false) {").replace("if (compact > 0) {","if (false) {")
 .replace("reading(154, heartRate, (heartRate - 40) / 110, heart, lilac, true)","reading(154, '--', -100, heart, lilac, true)")
 .replace("i / 30 <= progress ? accent : muted","n !== '--' && i / 30 <= progress ? accent : muted")
 .replace("d += circle(...pos(a, 32), 6.8, 'black') + circle(...pos(a, 32), 4.8, accent)","if (n !== '--') d += circle(...pos(a, 32), 6.8, 'black') + circle(...pos(a, 32), 4.8, accent)")
if(process.argv.includes('--picker-only')){
 render('active',{time:36570,charge:84},model(neutralSource));process.exit(0)
}
for(const [n,o] of Object.entries(fixtures))render(n,o)
// Missing HR represented honestly; no progress gauge is fabricated.
let missing=src.replace('String(num), sat(f), shape','String(num), sat(f), shape').replace('reading(154, heartRate, (heartRate - 40) / 110, heart, lilac, true)','reading(154, "--", -100, heart, lilac, true)').replace('d += circle(...pos(a, 32), 6.8, \'black\') + circle(...pos(a, 32), 4.8, accent)','if(n!=="--") d += circle(...pos(a, 32), 6.8, \'black\') + circle(...pos(a, 32), 4.8, accent)').replace('i / 30 <= progress ? accent : muted','n!=="--" && i / 30 <= progress ? accent : muted')
render('unavailable',{},model(missing))

// Selectable alternative live readings shown with clearly synthetic fixture inputs.
let custom=src.replace("reading(154, heartRate, (heartRate - 40) / 110, heart, lilac, true)","reading(154, 6248, .6248, (c)=>path('M0 -9L-4 -2L0 1L-5 9M0 1L5 7M-4 -2L-9 1M0 -9L6 -2','none',c,2.5),lilac,true)")
 .replace("reading(326, charge, charge / 100, battery, ice, false)","reading(326,'4°',0,(c)=>path('M-3 3V-8a3 3 0 0 1 6 0V3a6 6 0 1 1 -6 0Z','none',c,2.5),ice,false)")
 .replace("alpha(hot, scale(k, k, gauge(0, 0, String(num), sat(f), shape, ink, c, dim, steps)))", "alpha(hot,scale(k,k,num==='4°' ? label(num,0,-2,19.5,ink,-8,'index',56)+move(0,28,shape(c)) : gauge(0,0,String(num),sat(f),shape,ink,c,dim,steps)))")
render('steps-temperature-fixture',{},model(custom))
// READY state: no elapsed route, ETA pointer or deadline arc is claimed.
let idle=src
 .replace("const { now, end, goal, offset, eta, countdown, back, arrived } = trip(time, plan)","const now=0,end=0,goal=0,offset=-time/10,eta=plan.by,countdown=0,back=false,arrived=false")
 .replace("if (hot > 0 && i > 1 && i < 59)","if (false)")
 .replace("if (goal - end > 0.08)","if (false)")
 .replace("s +=\n    alpha(hot, circle(...pos(goal, 217), 14, lilac)) +\n    move(...pos(goal, 217), scale(0.78, 0.78, flag(mix('#121327', lilac, ambient))))","")
 .replace("s += needle(end, lilac, 17, true) + needle(now, ice, 8 - 3 * ambient, false)","s += needle(now, ice, 8 - 3 * ambient, false)")
 .replace("if (compact < 1) {","if (false) {")
 .replace("if (compact > 0) {","if (false) {")
 .replace("  function reading(x, num, f, shape, c, steps) {","  s += move(194,144,flag(lilac))+label('READY',254,144,19,lilac,-42,'code',105)+move(202,185,home(lilac))+label(clock(plan.by),253,185,18.5,ink,-22,'index',75)\n  function reading(x, num, f, shape, c, steps) {")
render('ready',{time:32400},model(idle))
