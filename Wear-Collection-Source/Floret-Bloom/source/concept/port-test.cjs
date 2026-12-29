// SPDX-License-Identifier: GPL-3.0-or-later
const assert=require('node:assert/strict')
const {bloom}=require('./original-studio.cjs')
const TAU=2*Math.PI,S=40,N=48
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
const profiles={}
for(let n=1;n<=12;n++){
 const d=Math.PI/n
 profiles[n]=[
   Array.from({length:S+1},(_,i)=>bloom(n,n,1,d*i/S)),
   Array.from({length:S+1},(_,i)=>bloom(n,n,1,2*d+d*i/S))
 ]
}
function radius(n,a){
 const d=Math.PI/n,high=a<=d
 const local=high?a:Math.abs((a+d)%(2*d)-d)
 const z=clamp(local/d*S,0,S),i=clamp(Math.floor(z),0,S-1)
 const p=profiles[n][high?0:1]
 return p[i]+(p[i+1]-p[i])*(z-i)
}
function edge(from,to,t,a){
 const f=t*t*(3-2*t)
 if(to>1){
  const k=a*(from+(to-from)*f)
  const r0=radius(from,Math.min(Math.PI,k/from)),r1=radius(to,Math.min(Math.PI,k/to))
  return r0+(r1-r0)*f+Math.sin(t*Math.PI)*Math.sin(t*Math.PI*2.8)*3*a/Math.PI
 }
 const r0=radius(from,a),r1=radius(to,a)
 return r0+(r1-r0)*f-Math.sin(f*Math.PI)*9*(1-Math.cos(a))*.5
}
let maximum=0,quantizedMaximum=0,total=0
for(let n=1;n<=12;n++){
 const from=n===1?12:n-1
 for(let i=0;i<=N;i++){
  const t=i/N
  for(let j=0;j<=720;j++){
   const a=Math.PI*j/720
   const p=edge(from,n,t,a)
   const exact=bloom(from,n,t,a)
   maximum=Math.max(maximum,Math.abs(p-exact));total++
   const half=clamp(t+.5/N,0,1)
   quantizedMaximum=Math.max(quantizedMaximum,Math.abs(p-bloom(from,n,half,a)))
  }
 }
}
assert(maximum<.3,maximum)
assert(quantizedMaximum<9,quantizedMaximum)
console.log(total,'sampled morph/bearing comparisons;',maximum.toFixed(4),'px max spark lookup error;',quantizedMaximum.toFixed(4),'px max half-frame contour difference')
