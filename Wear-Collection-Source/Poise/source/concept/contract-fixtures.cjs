// SPDX-License-Identifier: GPL-3.0-or-later
const fs=require('node:fs'),{nativeLayout}=require('./native-model.cjs')
let lines=['<WffContract version="1">']
const fixtures=[
  [0,false,false],[.05,false,false],[.35,false,false],[.55,false,false],[23.8,false,false],
  [9*3600+59*60+59.99,false,false],[10*3600+48*60+5.35,false,false],
  [10*3600+48*60+30,false,false],[10*3600+48*60+55,false,false],
  [17*3600+57*60+1,false,false],[23*3600+59*60+59.999,false,false],
  [0,true,false],[10*3600+48*60,true,false],[23*3600+59*60,true,false],
  [6*3600+24*60+48,false,true],[10*3600+48*60+5,false,true],
]
function time(t){
  let ms=Math.round(t*1000),h=Math.floor(ms/3600000),m=Math.floor(ms/60000)%60,s=Math.floor(ms/1000)%60
  return [h,m,s].map(a=>String(a).padStart(2,'0')).join(':')+'.'+String(ms%1000).padStart(3,'0')
}
for(let [n,[t,a,b]] of fixtures.entries()){
  const mode=a?'AMBIENT':'ACTIVE',prefix=a?'a':'l',l=nativeLayout(t,a,b)
  lines.push(`  <Scenario id="poise-${n}" mode="${mode}" time="${time(t)}">`)
  lines.push(`    <Set name="CONFIGURATION.motion" type="string" value="${b?'balanced':'transfer'}" />`)
  lines.push(`    <Set name="CONFIGURATION.palette" type="string" value="${['original','frost','amber','mono'][n%4]}" />`)
  lines.push(`    <Visible select="//Group[@name='Active']" count="${a?0:1}" />`)
  lines.push(`    <Visible select="//Group[@name='Ambient']" count="${a?1:0}" />`)
  lines.push(`    <Visible select="//Group[@name='Divider']" count="${a||b?0:1}" />`)
  function r(name,v,eps=.0001){lines.push(`    <Reference name="${name}" equals="${v}" epsilon="${eps}" />`)}
  if(!a)r('phase',l.f)
  for(let i=0;i<2;i++){
    let row=l.rows[i],p=prefix+(row.top?'h':'m')
    for(let [key,val] of Object.entries({h:row.h,k:row.k,target:row.target,correction:row.correction,x:row.x,y:row.y,width0:row.sizes[0],width1:row.sizes[1]}))r(p+key,val,key==='target'?.001:.0001)
    for(let j=0;j<2;j++)lines.push(`    <Visible select="//Group[@name='${p}Digit${j}']" count="1" />`)
  }
  lines.push('  </Scenario>')
}
lines.push('</WffContract>')
fs.writeFileSync(process.argv[2],lines.join('\n')+'\n')
