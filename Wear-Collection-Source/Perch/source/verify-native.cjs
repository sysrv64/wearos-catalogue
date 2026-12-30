// SPDX-License-Identifier: GPL-3.0-or-later
// Evaluates the emitted XML's actual expression strings. This is a host model
// of native transforms, not an Android renderer or a device screenshot.
const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path')
const model=require('./model.cjs')
const cfg=JSON.parse(fs.readFileSync(process.argv[2],'utf8'))
// This independent original-art parity proof covers the three original
// palettes. The optional custom accent condition selects its Default branch
// for every original palette, but leaves all geometry under audit intact.
function originalPaletteScene(node) {
 const exprs=node.c.find(x=>x.t==='Expressions')
 if(node.t==='Condition'&&exprs?.c.length===1&&exprs.c[0].text==='[CONFIGURATION.palette] == "custom_accents"'){
  const fallback=node.c.find(x=>x.t==='Default')
  assert.ok(fallback&&fallback.c.length===1)
  return originalPaletteScene(fallback.c[0])
 }
 return {...node,c:node.c.map(originalPaletteScene)}
}
const root=originalPaletteScene(cfg.scene);const out=process.argv[3];
const palettes=cfg.palettes
const {sin,cos,sqrt,pow,abs,floor,round,PI}=Math
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const rad=x=>PI*x/180
const colorRgb=(r,g,b)=>'#'+[r,g,b].map(c=>round(c).toString(16).padStart(2,'0')).join('')
const cache=new Map()
function expr(s){
 if(!cache.has(s)){
  assert.doesNotMatch(s,/[;{}\x60]/)
  const text=s.replace(/\[([A-Z0-9_.a-z]+)\]/g,(_,k)=>{assert.ok(['HOUR_0_11','MINUTE','SECOND_MILLISECOND','CONFIGURATION.palette'].includes(k),k);return 'd['+JSON.stringify(k)+']'})
  cache.set(s,new Function('d','sin','cos','sqrt','pow','abs','floor','round','clamp','rad','colorRgb','return ('+text+')'))
 }
 const f=cache.get(s)
 return d=>f(d,sin,cos,sqrt,pow,abs,floor,round,clamp,rad,colorRgb)
}
function vars(t,theme=0){
 const sec=((t%60)+60)%60
 return {'HOUR_0_11':((floor(t/3600)%12)+12)%12,'MINUTE':((floor(t/60)%60)+60)%60,
   SECOND_MILLISECOND:sec,'CONFIGURATION.palette':['sage','mist','maple'][theme]}
}
function attrs(el,d,ambient=false){
 const a={...el.a}
 for(const t of el.c.filter(x=>x.t==='Transform'))a[t.a.target]=expr(t.a.value)(d)
 if(ambient)for(const v of el.c.filter(x=>x.t==='Variant'&&x.a.mode==='AMBIENT'))a[v.a.target]=v.a.value
 return a
}
const child=(el,tag,name=null)=>el.c.find(x=>x.t===tag&&(name===null||x.a.name===name))
function branches(c,d){
 const ex=child(c,'Expressions')
 const selected=c.c.filter(x=>x.t==='Compare'&&expr(ex.c.find(e=>e.a.name===x.a.expression).text)(d))
 // Phase dispatch has a neutral wrapper; the minute-only condition
 // still selects exactly the original named plan.
 return selected.flatMap(x=>x.c).flatMap(x=>(
  x.t==='Group' && /^(OldTwig|CurrentTwig|Rest|Flight)Phase$/.test(x.a.name)
   ? branches(child(x,'Condition'),d) : [x]))
}
function drawableName(p){return child(p,'Image').a.resource}
function images(n){return n.c.filter(x=>x.t==='PartImage')}
const act=child(root,'Group','Interactive'),amb=child(root,'Group','Ambient')
assert.ok(act&&amb)
const tests=act.c.filter(x=>x.t==='Condition')
assert.equal(tests.length,4)
const [oldTwig,currentTwig,rest,flight]=tests
const visible=d=>[...branches(rest,d),...branches(flight,d)]
const maxerr={}
function close(k,a,b,t,tolerance=2e-6){
 const err=abs(Number(a)-Number(b))
 maxerr[k]=Math.max(maxerr[k]||0,err)
 assert.ok(err<=tolerance, `${k} t=${t}: ${a} != ${b}, error ${err}`)
}
let count=0,flightCount=0
function checkState(t){
 const d=vars(t);const m=model.movement(t,true)
 const v=visible(d);assert.equal(v.length,1,'Exactly one bird pose at '+t)
 const p=child(v[0],'Group','BirdPose'),mirror=child(p,'Group','BirdMirror'),nod=child(mirror,'Group','BirdNod')
 const a=attrs(p,d);close('birdFootX',a.x-176,m.foot[0],t);close('birdFootY',a.y-160,m.foot[1],t)
 close('birdAngle',a.angle,m.angle,t);close('birdScale',attrs(mirror,d).scaleX,m.face*m.width,t)
 close('birdNod',attrs(nod,d).angle,m.nod,t)
 close('legsAlpha',attrs(images(mirror).find(i=>drawableName(i)==='bird_legs'),d).alpha/255,1-m.flight,t)
 close('wingAngle',attrs(images(nod).find(i=>drawableName(i)==='bird_wing'),d).angle,m.wing,t)
 close('tailAngle',attrs(images(nod).find(i=>drawableName(i)==='bird_tail'),d).angle,5*m.flight,t)
 const eye=images(nod).find(i=>drawableName(i)==='bird_eye')
 close('openEye',attrs(eye,d).alpha/255,1-m.blink,t)
 const lid=images(nod).find(i=>drawableName(i)==='bird_blink')
 if(lid)close('closedEye',attrs(lid,d).alpha/255,m.blink,t)
 function twig(c,target,grow,key){
  const a=branches(c,d);const wanted=target&&target.twig&&grow>0
  assert.equal(a.length,wanted?1:0,key+' t='+t)
  if(wanted){
   const l=attrs(child(child(a[0],'PartDraw'),'Line'),d)
   for(const [k,z] of [['startX',0],['startY',1]]){
    close(key+k,Number(l[k])-240,target.start[z],t)
   }
   close(key+'endX',Number(l.endX)-240,target.start[0]*(1-grow)+target.end[0]*grow,t)
   close(key+'endY',Number(l.endY)-240,target.start[1]*(1-grow)+target.end[1]*grow,t)
  }
 }
 twig(oldTwig,m.old,m.retract,'oldTwig');twig(currentTwig,m.p,m.grow,'newTwig')
 const layout=model.layout(t)
 close('hourAngle',attrs(child(act,'Group','HourLeaf'),d).angle,layout.ha,t)
 close('minuteAngle',attrs(child(act,'Group','MinuteStem'),d).angle,layout.ma,t)
 const aod=model.layout(floor(t/60)*60)
 close('aodHourAngle',attrs(child(amb,'Group','HourLeaf'),d,true).angle,aod.ha,t)
 close('aodMinuteAngle',attrs(child(amb,'Group','MinuteStem'),d,true).angle,aod.ma,t)
 assert.equal(Number(attrs(act,d,true).alpha),0)
 assert.equal(Number(attrs(amb,d,true).alpha),255)
 if(m.old)flightCount++
 count++
}
const samples=[0,.014,.11,.31,.558,.62,.75,1.09,1.239,1.24,2.1,2.24,2.61,2.91,4.14,10.04,10.245,10.489,20.43,30.2,40.2,50.2,59.999]
for(let i=0;i<720;i++){
 const t=i*60;
 // Fractional events at flight, hops, blink, head nod; all whole seconds.
 for(let k=0;k<60;k++)checkState(t+k)
 for(const a of samples)checkState(t+a)
}
// Bound the optional editor slot away from every authored moving element.
const slot=child(root,'ComplicationSlot'),sx=+slot.a.x,sy=+slot.a.y,sw=+slot.a.width,sh=+slot.a.height
assert.ok(Math.hypot(sx-240,sy+sh-240)>182)
assert.ok(Math.hypot(sx+sw-240,sy-240)<240)
assert.equal(child(slot,'DefaultProviderPolicy').a.defaultSystemProvider,'EMPTY')
// WFF scene palettes use exact original source channels, including bark and vein.
// Every color transform must select one of the original seven calculated values.
const allNodes=(el)=>[el,...el.c.flatMap(allNodes)]
for(const n of allNodes(root)){
 for(const t of n.c.filter(x=>x.t==='Transform'&&['color','tintColor'].includes(x.a.target))){
  for(let theme=0;theme<3;theme++){
   const actual=expr(t.a.value)(vars(36582,theme)).toLowerCase()
   assert.ok(palettes[theme].map(x=>x.toLowerCase()).includes(actual))
  }
 }
}
// Render evaluated XML with the exact generated PNG masks and native shape math.
// This validates geometry and asset placement; native compositor antialiasing is untested.
function render(el,d,aod){
 if(el.t==='Condition')return branches(el,d).map(n=>render(n,d,aod)).join('')
 if(el.t==='Scene')return el.c.map(n=>render(n,d,aod)).join('')
 if(el.t==='ComplicationSlot')return '' // default provider EMPTY
 if(!['Group','PartDraw','PartImage'].includes(el.t))return ''
 const a=attrs(el,d,aod),alpha=Number(a.alpha??255)/255
 if(alpha<=0)return ''
 const x=Number(a.x||0),y=Number(a.y||0),w=Number(a.width),h=Number(a.height)
 const px=Number(a.pivotX??.5)*w,py=Number(a.pivotY??.5)*h
 const angle=Number(a.angle||0),sx=Number(a.scaleX??1),sy=Number(a.scaleY??1)
 let s=''
 if(el.t==='Group')s=el.c.map(n=>render(n,d,aod)).join('')
 if(el.t==='PartImage'){
  const name=drawableName(el);const color=a.tintColor.toLowerCase();const blob=cfg.colors[name]?.[color];assert.ok(blob,name+' '+color)
  s=`<image width="${w}" height="${h}" xlink:href="data:image/png;base64,${blob}"/>`
 }
 if(el.t==='PartDraw')for(const n of el.c){
  if(!['Line','Ellipse'].includes(n.t))continue
  const b=attrs(n,d,aod);const fill=child(n,'Fill'),stroke=child(n,'Stroke')
  let style=''
  if(fill)style+=` fill="${attrs(fill,d,aod).color}"`
  else style+=' fill="none"'
  if(stroke){
   const st=attrs(stroke,d,aod);style+=` stroke="${st.color}" stroke-width="${st.thickness}" stroke-linecap="round" stroke-linejoin="round"`
  }
  if(n.t==='Line')s+=`<path d="M${b.startX} ${b.startY}L${b.endX} ${b.endY}"${style}/>`
  else s+=`<ellipse cx="${Number(b.x)+Number(b.width)/2}" cy="${Number(b.y)+Number(b.height)/2}" rx="${Number(b.width)/2}" ry="${Number(b.height)/2}"${style}/>`
 }
 if(!s)return ''
 return `<g transform="translate(${x} ${y}) translate(${px} ${py}) rotate(${angle}) scale(${sx} ${sy}) translate(${-px} ${-py})" opacity="${alpha}">${s}</g>`
}
function wffSvg(t,theme,ambient){
 return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="480" height="480" viewBox="0 0 480 480"><circle cx="240" cy="240" r="240" fill="black"/>'+render(root,vars(t,theme),ambient)+'</svg>'
}
fs.mkdirSync(out,{recursive:true})
const fixtures=[
 ['sage_active',36582,0,0],['sage_aod',36582,0,1],
 ['mist_active',36582,1,0],['mist_aod',36582,1,1],
 ['maple_active',36582,2,0],['maple_aod',36582,2,1],
 ['twig',7*3600+42,0,0],['noon',12*3600+22,0,0],
 ['hop',36580.24,0,0],['flight',36600.62,2,0],
 ['minute_zero',0.62,1,0],['blink',36584.14,0,0]]
for(const [n,t,theme,ambient] of fixtures){
 fs.writeFileSync(path.join(out,n+'-native.svg'),wffSvg(t,theme,!!ambient))
 fs.writeFileSync(path.join(out,n+'-reference.svg'),model.svg({time:t,theme,ambient,animate:true},480))
}
console.log(JSON.stringify({states:count,flightStates:flightCount,maxAbsoluteError:maxerr,fixtures:fixtures.length,expressionCount:cache.size},null,2))
