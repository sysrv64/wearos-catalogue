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
for(let i=0;i<times.length;i++)for(const ambient of [false,true]){
 const time=round(times[i]*1000)/1000,t=ambient?floor(time/60)*60:time,p=ambient?'a':'l'
 const {h,m,open}=joint(t),[x,y]=dateSlot(t)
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
   const d=drive(t,idx),points=spine(d.length,d.deflection)
   // At a minute wrap source age uses nearest modulo 60.
   ref(k+'idx',idx,0);ref(k+'len',d.length);ref(k+'deflection',d.deflection,.0001);ref(k+'glow',d.light,.0001)
   for(const q of i%3===0?[8,16]:[16]){ref(k+'x'+q,240+points[q][0],.0001);ref(k+'y'+q,240+points[q][1],.0001)}
  }
 }
 lines.push('  </Scenario>')
}
lines.push('</WffContract>')
writeFileSync(process.argv[2],lines.join('\n')+'\n')
