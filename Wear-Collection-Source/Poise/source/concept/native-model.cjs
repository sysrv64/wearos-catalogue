// SPDX-License-Identifier: GPL-3.0-or-later
// Source-derived WFF approximation: exact row area after discrete outline choice.
const master = require('./digits.json')
const original = require('./studio.cjs')
const widths = [1, .61, .955, .98, 1.036, .945, .985, .935, 1, .985]
const min = Math.min, max = Math.max
function ink(ch,index) {
  const k=min(14,Math.floor(index)), u=index-k, m=master[+ch].m
  return m[k].area*(1-u)+m[k+1].area*u+4*u*(1-u)*(m[k].mid-(m[k].area+m[k+1].area)/2)
}
function qrow(r,ambient=false) {
  const step=ambient?2:4, first=ambient?9:8, last=ambient?22:56
  let best=first, err=Infinity
  for(let k=first;k<=last;k++){
    let e=Math.abs(original.printed(r,r.text,k/step)-r.target)
    if(e<err){best=k;err=e}
  }
  const area=original.printed(r,r.text,best/step)
  const correction=r.target/area
  const sizes=r.sizes.map(v=>v*correction)
  const w=sizes[0]+sizes[1]+r.gap
  const x=240-w/2+(r.top?-1:1)*(137-w/2)*.94
  return {...r,i:best/step,k:best,sizes,w,x,area,correction}
}
function nativeLayout(time,ambient=false,balanced=false){
  let t=time
  if(!ambient&&balanced)t=Math.floor(time/60)*60+30;
  const lay=original.layout(t,ambient)
  return {...lay, rows:lay.rows.map(r=>qrow(r,ambient)),sec:((time%60)+60)%60}
}
module.exports={master, widths,ink,qrow,nativeLayout}
