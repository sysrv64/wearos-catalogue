// SPDX-License-Identifier: GPL-3.0-or-later
const {writeFileSync}=require('fs')
const {drive,spine,joint,dateSlot,meeting}=require('./studio.cjs')
const {floor,round,PI}=Math
const times=[0,0.001,.035,.1,.32,.999,1,4.9,5.2,9.99,14.001,19.99,28.3,59.999,60,3600,10*3600+9*60+19.99,round(meeting*1000)/1000,meeting-12,meeting+12,6*3600+34*60+32.111,12*3600-0.001,12*3600,23*3600+59*60+59.999]
const days=[1,3,7],dates=[1,29,31],dateStrings=['2026-11-01','2026-12-29','2026-01-31']
let lines=['<WffContract version="1">']
const add=(tag,attrs)=>lines.push('    <'+tag+' '+Object.entries(attrs).map(([k,v])=>k+'="'+v+'"').join(' ')+' />')
function stamp(t){const d=new Date(round(t*1000));return d.toISOString().slice(11,23)}
function ref(name,equals,epsilon=.00001){add('Reference',{name,equals,epsilon})}
function visible(select,count){add('Visible',{select,count})}
function resources(select,equals){add('Resources',{select,equals})}
function attr(select,target,equals,epsilon=.0001){add('Attribute',{select,target,equals,epsilon})}
// Native source stores only three bent-reed references and emits a bounded
// six-segment polynomial for their geometry; older reeds are exact lines.
// Keep independent original 16-segment comparison, including both half/tip,
// so a change to the approximation cannot weaken the visual geometry oracle.
const N=6
function coefficient(j,power,denom){
 return Number((Array.from({length:j},(_,m)=>(1.5*((m+.5)/N)*(2-(m+.5)/N))**power).reduce((a,b)=>a+b,0)/(denom*N)).toFixed(6))
}
function point(j,L,d){
 return [coefficient(j,1,1)*d,
   5+Number((1-j/N).toFixed(6))*L+coefficient(j,2,2)*d*d/L+coefficient(j,4,8)*d**4/L**3]
}
let bound=0
for(let i=0;i<60;i++)for(let k=-60;k<180;k++){
 const {length:L,deflection:d}=drive(i+k/120,i),original=spine(L,d)
 for(let j of [3,6]){
  const [x,y]=point(j,L,d),[u,v]=original[j/N*16]
  bound=Math.max(bound,Math.hypot(x-u,y-(v+212)))
 }
}
if(bound>.05)throw Error('Closed-form native reed approximation exceeds 0.05px: '+bound)
console.log('Pluck half/tip geometry against original 16-segment spine:',bound.toFixed(7),'px')

for(let i=0;i<times.length;i++)for(const ambient of [false,true]){
 const time=round(times[i]*1000)/1000,t=ambient?floor(time/60)*60:time,p=ambient?'a':'l'
 const clockTime=ambient?t:floor(t);const {h,m,open}=joint(clockTime),[x,y]=dateSlot(clockTime)
 const site=y>0?0:y<0?1:x>0?2:3,week=days[i%3],date=dates[i%3]
 lines.push('  <Scenario id="fixture-'+i+'-'+(ambient?'a':'l')+'" mode="'+(ambient?'AMBIENT':'ACTIVE')+'" time="'+stamp(time)+'" date="'+dateStrings[i%3]+'">')
 add('Set',{name:'DAY_OF_WEEK',type:'number',value:week});add('Set',{name:'DAY',type:'number',value:date})
 visible("//Group[@name='Active']",ambient?0:1)
 visible("//Group[@name='Ambient']",ambient?1:0)
 visible("//Group[starts-with(@name,'Reed_')]",ambient?60:53)
 visible("//Group[starts-with(@name,'Moving_')]",ambient?0:7)
 visible("//Group[@name='Plectrum']",ambient?0:1)
 visible("//Group[@name='Jaw_l' or @name='Jaw_r']",2)
 visible("//Group[@name='MinuteHand']",1)
 ref(p+'hour',h);ref(p+'long',m);ref(p+'open',open);ref(p+'site',site,0)
 if(site<2){
  resources("//Group[@name='DateStamp']//Image",'pluck_calendar_'+week+'_'+date)
  visible("//Group[@name='Side']",0)
 }else{
  resources("//Group[@name='Weekday']//Image",'pluck_week_'+week)
  resources("//Group[@name='Day']//Image",'pluck_day_'+date)
  visible("//Group[@name='Horizontal']",0)
 }
 if(!ambient){
  for(let j=0;j<7;j++){
   const idx=(floor(t)%60+j-5+60)%60,k='lr'+j
   const d=drive(t,idx),L=d.length,delta=d.deflection
   // At minute wrap source age uses nearest modulo 60. Check the same
   // index, length and glow for every native moving position irrespective
   // of whether it is bent, and the actual major/minor Line attributes
   // rather than obsolete reference-only endpoint proxies.
   ref(k+'idx',idx,0);ref(k+'len',L);ref(k+'glow',d.light,.0001)
   const group="//Group[@name='Moving_"+j+"']",role=group+"//Group[@name='Major' or @name='Minor']"
   if([0,13,23].includes(i))attr(group,'angle',idx*6)
   if(j>=4)ref(k+'deflection',delta,.0001)
   else if(Math.abs(delta)>1e-10)throw Error('Straight reed source age has nonzero deflection')
   const x0=j<4?10:22
   const straight=role+"//PartDraw[@name='Straight']/Line"
   if(j<4||Math.abs(delta)<=.00001){
    // A line's root and tip also determine its exact midpoint.
    attr(straight,'startX',x0);attr(straight,'startY',5+L)
    attr(straight,'endX',x0);attr(straight,'endY',5)
   }else{
    visible(straight,0)
    for(const q of i%3===0?[3,6]:[6]){
     const [x,y]=point(q,L,delta),sel=role+"//PartDraw[@name='Segment_"+(q-1)+"']/Line"
     attr(sel,'endX',x0+x);attr(sel,'endY',y)
    }
   }
  }
 }
 lines.push('  </Scenario>')
}
lines.push('</WffContract>')
writeFileSync(process.argv[2],lines.join('\n')+'\n')
