// SPDX-License-Identifier: GPL-3.0-or-later
// Check the actual authored WFF reference expressions against the previous
// sampled interpolant. This is mathematical host evidence, not a WFF renderer.
const assert=require('node:assert/strict')
const {execFileSync}=require('node:child_process')
const path=require('node:path')
const {bloom}=require('./original-studio.cjs')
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
const S=40,N=48,rad=Math.PI/180
const profiles={}
for(let n=1;n<=12;n++){
 const d=Math.PI/n
 profiles[n]=[
   Array.from({length:S+1},(_,i)=>bloom(n,n,1,d*i/S)),
   Array.from({length:S+1},(_,i)=>bloom(n,n,1,2*d+d*i/S))
 ]
}
function legacyRadius(n,a){
 // Match the original generator's degree arithmetic exactly.
 const d=180/n
 a=clamp(a,0,180)
 const high=a<=d,local=high?a:Math.abs((a+d)%(2*d)-d)
 const z=clamp(local/d*S,0,S),i=clamp(Math.floor(z),0,S-1)
 const p=profiles[n][high?0:1]
 return p[i]+(p[i+1]-p[i])*(z-i)
}
function legacyEdge(hour,to,relative,frame){
 const t=frame/N,f=t*t*(3-2*t)
 const amount=hour+(to-hour)*f
 const old=legacyRadius(hour,to>1?clamp(relative*amount/hour,0,180):relative)
 const curr=legacyRadius(to,to>1?clamp(relative*amount/to,0,180):relative)
 return old+(curr-old)*f+(to>1?Math.sin(t*Math.PI)*Math.sin(t*Math.PI*2.8)*3*relative/180:-Math.sin(f*Math.PI)*9*(1-Math.cos(relative*rad))/2)
}
let radiusError=0,edgeError=0,sparkError=0,count=0
for(let n=1;n<=12;n++){
 // Dense all-lobe sample plus explicit profile branch boundaries.
 const angles=Array.from({length:1441},(_,i)=>i/8)
 for(let j=0;j<=n;j++) angles.push(j*180/n,clamp(j*180/n-1e-9,0,180),clamp(j*180/n+1e-9,0,180))
 for(const angle of angles){
  const r=context({},{previousHour:n,hourCount:n,oldAngle:angle,newAngle:angle})
  const old=legacyRadius(n,angle)
  radiusError=Math.max(radiusError,Math.abs(r('oldradius')-old),Math.abs(r('newradius')-old))
  count++
 }
}
assert.ok(radiusError<1e-6,radiusError)
function ease(z){return z*z*(3-2*z)}
for(let h=0;h<12;h++){
 for(let m of [0,1,15,30,59]){
  const msList=m===0?[0,1,12,24,100,480,550,920,1140,1159,1160,1161,2000,30000,59999]:[0,1,999,4500,25821,59999]
  for(let ms of msList)for(let still of [false,true]){
    const r=context({HOUR_0_11:h,MINUTE:m,SECOND:Math.floor(ms/1000),MILLISECOND:ms%1000,'CONFIGURATION.motion':still?'still':'animated'})
    const sec=ms/1000, hour=h*30+m*.5+sec/120,minute=m*6+sec/10,second=sec*6
    const rel=Math.abs((second-hour+900)%360-180)
    const frame=clamp(Math.floor((still?1:clamp((m*60+sec)/1.16,0,1))*48+.5),0,48)
    const n=h||12,prev=n===1?12:n-1
    const edge=legacyEdge(prev,n,rel,frame)
    const spark=edge+9*(1-ease(clamp((edge-123)/37,0,1)))
    const sep=Math.abs((second-minute+900)%360-180)*rad*spark
    const scale=ease(clamp((sep-6)/23,0,1))
    assert.ok(Math.abs(r('hourAngle')-hour)<1e-8)
    assert.ok(Math.abs(r('minuteAngle')-minute)<1e-8)
    assert.ok(Math.abs(r('secondAngle')-second)<1e-8)
    assert.equal(r('frame'),frame)
    edgeError=Math.max(edgeError,Math.abs(r('edge')-edge))
    sparkError=Math.max(sparkError,Math.abs(r('sparkRadius')-spark),50*Math.abs(r('sparkScale')-scale))
    count++
  }
 }
}
assert.ok(edgeError<1e-6,edgeError)
assert.ok(sparkError<1e-5,sparkError)
console.log(JSON.stringify({comparisons:count,maxRadiusError:radiusError,maxEdgeError:edgeError,maxSparkError:sparkError}))
