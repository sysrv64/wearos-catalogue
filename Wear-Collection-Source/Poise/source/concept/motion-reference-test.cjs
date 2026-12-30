// SPDX-License-Identifier: GPL-3.0-or-later
// Check actual generated WFF reference expressions against the retained source
// vector model. Host mathematics only; does not measure a device frame rate.
const assert=require('node:assert/strict')
const {execFileSync}=require('node:child_process')
const path=require('node:path')
const {nativeLayout,ink,widths}=require('./native-model.cjs')
const xml=path.resolve(__dirname,'../../res/raw/watchface.xml')
const definitions=JSON.parse(execFileSync('python3',['-c',`
import json,sys,xml.etree.ElementTree as E
r=E.parse(sys.argv[1])
print(json.dumps({ref.get('name'):next(t.get('value') for t in p.findall('Transform') if t.get('target')==ref.get('source')) for p in r.iter() for ref in p.findall('Reference')}))
`,xml],{encoding:'utf8'}))
const expressions=Object.fromEntries(Object.entries(definitions).map(([k,v])=>[
 k,new Function('r','s','clamp',`const {abs,cos,sin,floor,pow}=Math;return (${v.replace(/\[REFERENCE\.([^\]]+)\]/g,(_,n)=>`r(${JSON.stringify(n)})`).replace(/\[([^\]]+)\]/g,(_,n)=>`s[${JSON.stringify(n)}]`)})`)
]))
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
function context(s,overrides={}){
 const values={...overrides}
 function get(n){
   if(Object.hasOwn(values,n))return values[n]
   assert.ok(expressions[n],n)
   return values[n]=expressions[n](get,s,clamp)
 }
 return get
}
let count=0,maxGeometryError=0,maxCorrectionError=0,maxAreaError=0
for(let minute=0;minute<1440;minute++){
 for(const [ms,ambient,balanced] of [[0,false,false],[1,false,false],[80,false,false],[274,false,false],[549,false,false],[550,false,false],[551,false,false],[31000,false,false],[59999,false,false],[0,true,false],[9000,false,true]]){
  const t=minute*60+ms/1000, h=Math.floor(minute/60),m=minute%60
  const r=context({HOUR_0_23:h,MINUTE:m,SECOND:Math.floor(ms/1000),MILLISECOND:ms%1000,'CONFIGURATION.motion':balanced?'balanced':'transfer'})
  const expected=nativeLayout(t,ambient,balanced)
  for(const row of expected.rows){
   const prefix=(ambient?'a':'l')+(row.top?'h':'m')
   const k=r(prefix+'k'),digits=[...row.text].map(Number)
   assert.equal(k,row.k)
   assert.ok(Math.abs(r(prefix+'quant')-(widths[digits[0]]*ink(digits[0],row.i)+widths[digits[1]]*ink(digits[1],row.i)))<2e-11)
   maxCorrectionError=Math.max(maxCorrectionError,Math.abs(r(prefix+'correction')-row.correction))
   for(const [key,value] of Object.entries({h:row.h,x:row.x,y:row.y,width0:row.sizes[0],width1:row.sizes[1]})){
    maxGeometryError=Math.max(maxGeometryError,Math.abs(r(prefix+key)-value))
   }
   const area=row.h*(r(prefix+'width0')*ink(digits[0],row.i)+r(prefix+'width1')*ink(digits[1],row.i))
   maxAreaError=Math.max(maxAreaError,Math.abs(area-row.target))
   count++
  }
 }
}
assert.ok(maxGeometryError<1e-6,maxGeometryError)
assert.ok(maxCorrectionError<1e-8,maxCorrectionError)
assert.ok(maxAreaError<1e-6,maxAreaError)
console.log(JSON.stringify({rows:count,maxGeometryError,maxCorrectionError,maxAreaError}))
