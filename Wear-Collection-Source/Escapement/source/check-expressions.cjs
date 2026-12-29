// SPDX-License-Identifier: GPL-3.0-or-later
// Host evaluation of the actual authoring XML, not an Android renderer.
const fs=require('fs'),path=require('path');
const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const root=input.xml, metrics=input.metrics, crops=input.crops, base=input.base;
const out=process.argv[3],assetRoot=process.argv[4];
const children=(n,t)=>n.children.filter(c=>!t||c.tag===t);
const first=(n,t)=>children(n,t)[0];
const scene=first(root,'Scene');
const refs=children(first(scene,'Group'),'PartDraw').map(p=>{const q=first(p,'Line');return [first(q,'Reference').a.name,first(q,'Transform').a.value]});
const walk=n=>[n,...n.children.flatMap(walk)];
const active=walk(scene).find(n=>n.tag==='Group'&&n.a.name==='Active_sage');
const ambient=walk(scene).find(n=>n.tag==='Group'&&n.a.name==='Ambient_sage');
const activeArc=walk(active).find(n=>n.tag==='Arc'&&children(n,'Transform').some(t=>t.a.target==='endAngle'));
const liveExpr=children(activeArc,'Transform').find(t=>t.a.target==='endAngle').a.value;
if(JSON.stringify(first(scene,'Group')).includes('[SECOND]')||JSON.stringify(ambient).includes('[SECOND]'))throw Error('Second-driven ambient-visible branch');
const compiled=new Map(),radians=a=>a*Math.PI/180;
const lookup=(n,d)=>{if(!(n in d))throw Error('Unknown source '+n);return d[n]};
function evaluate(e,d){
 if(typeof e!=='string')return e;
 let f=compiled.get(e);
 if(!f){const js=e.replace(/\[([^\]]+)\]/g,(_,n)=>'read('+JSON.stringify(n)+')');f=new Function('read','clamp','floor','rad','sin','cos','textLength','numberFormat','return ('+js+');');compiled.set(e,f)}
 let v=f(n=>lookup(n,d),(x,a,b)=>Math.max(a,Math.min(b,x)),Math.floor,radians,Math.sin,Math.cos,x=>String(x??'').length,(fmt,x)=>String(x));
 if(typeof v==='number'&&!Number.isFinite(v))throw Error('Nonfinite '+e);
 return v;
}
function runtime(h,m,s,date,theme='sage',format='h24',system24=true){
 const d={'HOUR_0_23':h,'HOUR_1_12':h%12||12,'MINUTE':m,'SECOND':s,'DAY':date,'AMPM_STATE':h<12?0:1,'IS_24_HOUR_MODE':system24,'CONFIGURATION.palette':theme,'CONFIGURATION.clock_format':format};
 for(const [name,expr] of refs)d['REFERENCE.'+name]=evaluate(expr,d);
 return d;
}
const near=(a,b,msg)=>{if(Math.abs(a-b)>1e-6)throw Error(msg+': '+a+' vs '+b)};
function expected(h,m){
 const str=String(h).padStart(2,'0')+':'+String(m).padStart(2,'0');
 let l=1e9,r=-1e9,b=1e9,t=-1e9,at=0;const positions=[]
 for(const ch of str){
  const [gl,gb,gr,gt,adv]=metrics[ch];positions.push(at);
  l=Math.min(l,at+gl);r=Math.max(r,at+gr);b=Math.min(b,gb);t=Math.max(t,gt);at+=adv-64;
 }
 const k=Math.min(base,330/Math.max(1,r-l),76/Math.max(1,t-b));
 return {str,l,r,b,t,k,positions}
}
let count=0;
for(const format of ['h24','h12','device'])
 for(const system24 of format==='device'?[true,false]:[true])
  for(let h=0;h<24;h++)for(let m=0;m<60;m++){
   const s=(h+m)%60,d=runtime(h,m,s,31,'sage',format,system24);
   const hh=format==='h24'||(format==='device'&&system24)?h:h%12||12, exp=expected(hh,m), R=n=>d['REFERENCE.'+n];
   near(R('hour'),hh,'hour');near(R('left'),exp.l,'left');near(R('right'),exp.r,'right');
   near(R('bottom'),exp.b,'bottom');near(R('top'),exp.t,'top');near(R('k'),exp.k,'scale');
   for(let i=0;i<5;i++)near(R('at'+i),exp.positions[i],'advance');
   near(evaluate(liveExpr,d),-90+3*(m+s/60),'live angle');
   near(R('ambientAngle'),-90+3*m,'ambient angle');
   count++;
  }
console.log(count+' native XML time/data expression states matched source formula.');

const attr=(a,k,def)=>k in a?Number(a[k]):def;
function attrs(n,d){
 const a={...n.a};for(const t of children(n,'Transform'))a[t.a.target]=evaluate(t.a.value,d);return a
}
const deg=a=>a*Math.PI/180;
let masks='',maskNo=0;
function render(n,d,aod){
 const a=attrs(n,d), alpha=attr(a,'alpha',255)/255;
 switch(n.tag){
 case 'Scene':return children(n).filter(c=>c.tag!=='ComplicationSlot'&&!(c.tag==='Group'&&c.a.name==='DataAndInkMetrics')).map(c=>render(c,d,aod)).join('');
 case 'Group':{
  let al=alpha;
  for(const v of children(n,'Variant'))if(aod&&v.a.mode==='AMBIENT'&&v.a.target==='alpha')al=Number(v.a.value)/255;
  if(!al)return '';
  return '<g opacity="'+al+'">'+children(n).filter(c=>['Group','Condition','PartDraw','PartImage'].includes(c.tag)).map(c=>render(c,d,aod)).join('')+'</g>';
 }
 case 'Condition':{
  const es=first(n,'Expressions'), values={};for(const e of children(es,'Expression'))values[e.a.name]=evaluate(e.text,d);
  let result='';for(const c of children(n,'Compare'))if(values[c.a.expression])result+=children(c).map(x=>render(x,d,aod)).join('');
  return result;
 }
 case 'PartDraw':return '<g opacity="'+alpha+'">'+children(n).filter(c=>['Line','Ellipse','Arc'].includes(c.tag)).map(c=>render(c,d,aod)).join('')+'</g>';
 case 'Line':{
  const st=first(n,'Stroke').a;return '<line x1="'+a.startX+'" y1="'+a.startY+'" x2="'+a.endX+'" y2="'+a.endY+'" stroke="'+st.color+'" stroke-width="'+st.thickness+'" stroke-linecap="round"/>';
 }
 case 'Ellipse':{
  const f=first(n,'Fill'),st=first(n,'Stroke');
  return '<ellipse cx="'+(Number(a.x)+Number(a.width)/2)+'" cy="'+(Number(a.y)+Number(a.height)/2)+'" rx="'+Number(a.width)/2+'" ry="'+Number(a.height)/2+'" fill="'+(f?f.a.color:'none')+'"'+(st?' stroke="'+st.a.color+'" stroke-width="'+st.a.thickness+'"':'')+'/>';
 }
 case 'Arc':{
  const st=first(n,'Stroke').a,rr=Number(a.width)/2,cx=Number(a.centerX),cy=Number(a.centerY),start=Number(a.startAngle),end=Number(a.endAngle);
  if(end<=start)return '';
  const point=q=>[cx+rr*Math.sin(deg(q)),cy-rr*Math.cos(deg(q))];
  return '<path d="M'+point(start).join(' ')+' A'+rr+' '+rr+' 0 '+(end-start>180?1:0)+' 1 '+point(end).join(' ')+'" fill="none" stroke="'+st.color+'" stroke-width="'+st.thickness+'" stroke-linecap="round"/>';
 }
 case 'PartImage':{
  const resource=first(n,'Image').a.resource,uri='data:image/png;base64,'+fs.readFileSync(path.join(assetRoot,resource+'.png')).toString('base64');
  const x=Number(a.x),y=Number(a.y),w=Number(a.width)*attr(a,'scaleX',1),h=Number(a.height)*attr(a,'scaleY',1);
  if(!(w>0&&h>0&&Number.isFinite(x)&&Number.isFinite(y)))throw Error('Bad image geometry');
  const id='m'+(++maskNo);
  masks+='<mask id="'+id+'" maskUnits="userSpaceOnUse" x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'"><image x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" preserveAspectRatio="none" href="'+uri+'"/></mask>';
  return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+a.tintColor+'" mask="url(#'+id+')"/>';
 }
 case 'Transform':case 'Variant':case 'Localization':return '';
 default:throw Error('Unexpected visible node '+n.tag);
 }
}
for(const fixture of input.fixtures){
 const {name,h,m,s,date,theme,aod,format,system24}=fixture;
 const d=runtime(h,m,s,date,theme,format||'h24',system24??true);masks='';maskNo=0;
 const body=render(scene,d,aod),svg='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="480" height="480" viewBox="0 0 480 480"><defs><clipPath id="round"><circle cx="240" cy="240" r="240"/></clipPath>'+masks.replace(/ href=/g,' xlink:href=')+'</defs><g clip-path="url(#round)"><circle cx="240" cy="240" r="240" fill="black"/>'+body+'</g></svg>';
 fs.writeFileSync(path.join(out,name+'.svg'),svg); 
}
console.log(input.fixtures.length+' actual XML scenes evaluated to source-equivalent SVG fixtures');
const slot=first(scene,'ComplicationSlot');
if(first(slot,'DefaultProviderPolicy').a.defaultSystemProvider!=='EMPTY')throw Error('Provider not empty by default');
for(const typ of ['SHORT_TEXT','RANGED_VALUE']){
 const c=children(slot,'Complication').find(n=>n.a.type===typ);
 const exprs=walk(c).filter(n=>n.tag==='Expression');
 const param=walk(c).find(n=>n.tag==='Parameter').a.expression;
 for(const icon of ['','provider_icon'])for(const txt of ['','72']){
  const d={'COMPLICATION.MONOCHROMATIC_IMAGE':icon,'COMPLICATION.TEXT':txt,'COMPLICATION.RANGED_VALUE_VALUE':42};
  near(Number(evaluate(exprs[0].text,d))+Number(evaluate(exprs[1].text,d)),1,'provider icon branch partition');
  const expected=typ==='RANGED_VALUE'&&!txt?'42':txt;if(evaluate(param,d)!==expected)throw Error('Provider value mismatch');
 }
}
console.log('Actual optional provider conditions, supplied values and EMPTY default matched.');
