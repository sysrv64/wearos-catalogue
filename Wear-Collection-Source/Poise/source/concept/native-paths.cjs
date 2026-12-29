// SPDX-License-Identifier: GPL-3.0-or-later
// Construct derivative OFL glyph outlines from supplied Inter master curves.
const fs=require('node:fs'),{Path2D}=require('@napi-rs/canvas')
const {master}=require('./native-model.cjs')
const GW=112,GH=200,PAD=5
function glyph(d,i){
  const g=master[d],k=Math.min(14,Math.floor(i)),u=i-k,a=g.m[k].points,b=g.m[k+1].points
  let at=0;const next=()=>a[at]*(1-u)+b[at++]*u
  const X=()=>PAD+next()*GW,Y=()=>PAD+next()*GH
  const p=new Path2D;for(const cmd of g.cmd){
    if(cmd==='M')p.moveTo(X(),Y())
    if(cmd==='L')p.lineTo(X(),Y())
    if(cmd==='Q')p.quadraticCurveTo(X(),Y(),X(),Y())
    if(cmd==='Z')p.closePath()
  }
  return p
}
const code=(kind,k,d)=>({f:0xe000,e:0xe200,a:0xe400,b:0xe500}[kind]+(k-(kind==='a'?9:8))*10+d)
function paths(){
  let result=[]
  for(let d=0;d<10;d++){
    for(let k=8;k<=56;k++){
      const p=glyph(d,k/4)
      result.push([code('f',k,d),p.toSVGString()])
      result.push([code('e',k,d),glyph(d,k/4).stroke({width:2,join:1}).toSVGString()])
      result.push([code('b',k,d),glyph(d,k/4).stroke({width:6,join:1}).toSVGString()])
    }
    for(let k=9;k<=22;k++){
      const p=glyph(d,k/2)
      result.push([code('a',k,d),p.stroke({width:3.5,join:1}).toSVGString()])
    }
  }
  return result
}
if(require.main===module)fs.writeFileSync(process.argv[2],JSON.stringify(paths())+'\n')
module.exports={code,glyph}
