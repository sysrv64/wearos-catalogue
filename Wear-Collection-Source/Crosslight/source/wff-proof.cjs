// SPDX-License-Identifier: GPL-3.0-or-later
// Host interpreter for the actual emitted WFF subset. It is a mathematical
// proof and SVG reconstruction, never a Samsung/Google renderer claim.
const fs=require('node:fs'),path=require('node:path');
const root=process.argv[2],ast=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const fixtures=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
const out=process.argv[5],cache=new Map(),png=new Map(),filters=new Map();
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),rad=x=>x*Math.PI/180;
const {sin,cos,sqrt,round,floor,pow,abs}=Math;
function evaluate(expr,s){
 if(!cache.has(expr)){
  const js=expr.replace(/\[([A-Z][A-Z0-9_.a-z]*)\]/g,(_,k)=>'s['+JSON.stringify(k)+']')
  cache.set(expr,new Function('s','clamp','rad','sin','cos','sqrt','round','floor','pow','abs','numberFormat','return ('+js+')'))
 }
 const v=cache.get(expr)(s,clamp,rad,sin,cos,sqrt,round,floor,pow,abs,(_pattern,n)=>String(Math.round(n*100)/100))
 if(typeof v==='number'&&!Number.isFinite(v))throw Error('nonfinite: '+expr)
 return v;
}
function state(f){
 const t=((f.time%86400)+86400)%86400;
 const h=Math.floor(t/3600)%24,m=Math.floor(t/60)%60,sec=t%60;
 const ds=new Date(f.date??'2026-12-28T00:00:00Z');
 const s={HOUR_0_23:h,MINUTE:m,SECOND:Math.floor(sec),SECOND_MILLISECOND:sec,DAY:ds.getUTCDate(),MONTH:ds.getUTCMonth()+1,
 DAY_OF_WEEK:ds.getUTCDay()+1,
 'COMPLICATION.MONOCHROMATIC_IMAGE':'','COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT':'','COMPLICATION.TITLE':f.providerTitle??'',
 'COMPLICATION.TEXT':f.providerText??'','COMPLICATION.RANGED_VALUE_MAX':100,'COMPLICATION.RANGED_VALUE_MIN':0,'COMPLICATION.RANGED_VALUE_VALUE':84};
 const palette=ast.c.find(e=>e.t==='UserConfigurations').c.find(e=>e.a.id==='palette');
 if(palette.t!=='ListConfiguration')throw Error('Raster-family palette requires a WFF ListConfiguration');
 const theme=palette.c[f.theme??0];
 if(theme?.t!=='ListOption')throw Error('Missing palette option');
 // Authored artwork and literal gradients switch by option ID, not by a
 // fictitious ColorConfiguration value in this host model.
 s['CONFIGURATION.palette']=theme.a.id;return s
}
function get(e,s,f){
 const a={...e.a};
 for(const v of e.c)if(v.t==='Variant'&&f.ambient&&v.a.mode==='AMBIENT')a[v.a.target]=v.a.value;
 for(const v of e.c)if(v.t==='Transform')a[v.a.target]=evaluate(v.a.value,s);
 return a
}
const num=(v,d=0)=>v===undefined?d:Number(v);
const fm=(x)=>{if(!Number.isFinite(x))throw Error('not finite '+x);return (+x.toFixed(6)).toString()};
const color=(c,s)=>c?.startsWith('[')?s[c.slice(1,-1)]:c;
const gradients=[];
function paint(c){if(!c||!/^#[0-9A-Fa-f]{8}$/.test(c))return [c,1];return ['#'+c.slice(3),parseInt(c.slice(1,3),16)/255];}
function style(e,s,f){
 const fill=e.c.find(x=>x.t==='Fill'),stroke=e.c.find(x=>x.t==='Stroke');
 const fg=fill?.c.find(e=>e.t==='LinearGradient');
 let st;
 if(fg){
  const g=get(fg,s,f),id='g'+gradients.length;
  const colors=g.colors.split(' '),positions=g.positions.split(' ');
  gradients.push('<linearGradient id="'+id+'" gradientUnits="userSpaceOnUse" x1="'+g.startX+'" y1="'+g.startY+'" x2="'+g.endX+'" y2="'+g.endY+'">'+colors.map((c,i)=>{const [rgb,o]=paint(c);return '<stop offset="'+positions[i]+'" stop-color="'+rgb+'" stop-opacity="'+o+'"/>'}).join('')+'</linearGradient>');
  st=' fill="url(#'+id+')"';
 }else{
  const [rgb,o]=paint(fill?color(fill.a.color,s):'none');st=' fill="'+rgb+'" fill-opacity="'+o+'"';
 }
 if(stroke){const a=get(stroke,s,f),rg=stroke.c.find(e=>e.t==='RadialGradient');let col=color(a.color,s);
 if(rg){const g=get(rg,s,f),id='g'+gradients.length,colors=g.colors.split(' '),positions=g.positions.split(' ');
 gradients.push('<radialGradient id="'+id+'" gradientUnits="userSpaceOnUse" cx="'+g.centerX+'" cy="'+g.centerY+'" r="'+g.radius+'">'+colors.map((c,i)=>{const [rgb,o]=paint(c);return '<stop offset="'+positions[i]+'" stop-color="'+rgb+'" stop-opacity="'+o+'"/>'}).join('')+'</radialGradient>');col='url(#'+id+')';}
 st+=' stroke="'+col+'" stroke-width="'+fm(num(a.thickness))+'" stroke-linecap="'+(a.cap??'ROUND').toLowerCase()+'" stroke-linejoin="round"'}
 return st
}
function transform(a,body){
 const x=num(a.x),y=num(a.y),sx=num(a.scaleX,1),sy=num(a.scaleY,1),angle=num(a.angle),px=num(a.width)*num(a.pivotX,.5),py=num(a.height)*num(a.pivotY,.5),alpha=num(a.alpha,255);
 if(!body||alpha<=0)return '';
 const tr='translate('+fm(x)+' '+fm(y)+') translate('+fm(px)+' '+fm(py)+') rotate('+fm(angle)+') scale('+fm(sx)+' '+fm(sy)+') translate('+fm(-px)+' '+fm(-py)+')';
 return '<g transform="'+tr+'" opacity="'+fm(clamp(alpha/255,0,1))+'">'+body+'</g>'
}
function point(cx,cy,rx,ry,a){return [cx+rx*sin(rad(a)),cy-ry*cos(rad(a))]}
function image(a,e,s){
 const r=e.c.find(x=>x.t==='Image')?.a.resource;
 if(!r||r.startsWith('['))return '';
 if(!png.has(r))png.set(r,fs.readFileSync(path.join(root,'res/drawable-nodpi',r+'.png')).toString('base64'));
 const tint=color(a.tintColor,s);
 if(tint&&!filters.has(tint))filters.set(tint,'t'+filters.size);
 return '<image x="0" y="0" width="'+a.width+'" height="'+a.height+'" href="data:image/png;base64,'+png.get(r)+'"'+(tint?' filter="url(#'+filters.get(tint)+')"':'')+'/>'
}
function render(e,s,f){
 const a=get(e,s,f);
 switch(e.t){
  case 'WatchFace':return render(e.c.find(x=>x.t==='Scene'),s,f)
  case 'Scene':return '<rect width="480" height="480" fill="'+(a.backgroundColor??'#000')+'"/>'+kids(e,s,f)
  case 'Group':case 'PartDraw':if(num(a.alpha,255)<=0)return '';return transform(a,kids(e,s,f))
  case 'PartImage':if(num(a.alpha,255)<=0)return '';return transform(a,image(a,e,s))
  case 'PartText':{
    // Only optional user-provider branches use a system font.
    const font=e.c.find(x=>x.t==='Text').c.find(x=>x.t==='Font');
    const tmp=font.c.find(x=>x.t==='Template');let v='';
    if(tmp?.c[0])v=evaluate(tmp.c[0].a.expression,s)
    return transform(a,'<text x="'+(num(a.width)/2)+'" y="'+(num(a.height)/2)+'" dominant-baseline="middle" text-anchor="middle" font-size="'+font.a.size+'" fill="'+color(font.a.color,s)+'">'+String(v).replace(/[<>&]/g,'')+'</text>')
  }
  case 'Condition':{
   const expressions=e.c.find(x=>x.t==='Expressions').c;
   for(const c of e.c.filter(x=>x.t==='Compare')){
    const v=expressions.find(x=>x.a.name===c.a.expression);
    if(evaluate(v.text,s))return kids(c,s,f)
   }
   const d=e.c.find(x=>x.t==='Default');return d?kids(d,s,f):''
  }
  case 'ComplicationSlot':{
   const c=e.c.find(x=>x.t==='Complication'&&x.a.type===(f.providerType??'EMPTY'));
   return c?transform(a,kids(c,s,f)):''
  }
  case 'Line':return '<line x1="'+fm(num(a.startX))+'" y1="'+fm(num(a.startY))+'" x2="'+fm(num(a.endX))+'" y2="'+fm(num(a.endY))+'"'+style(e,s,f)+'/>'
  case 'Ellipse':return '<ellipse cx="'+fm(num(a.x)+num(a.width)/2)+'" cy="'+fm(num(a.y)+num(a.height)/2)+'" rx="'+fm(num(a.width)/2)+'" ry="'+fm(num(a.height)/2)+'"'+style(e,s,f)+'/>'
  case 'Rectangle':case 'RoundRectangle':return '<rect x="'+fm(num(a.x))+'" y="'+fm(num(a.y))+'" width="'+fm(num(a.width))+'" height="'+fm(num(a.height))+'" rx="'+fm(num(a.cornerRadiusX))+'" ry="'+fm(num(a.cornerRadiusY))+'"'+style(e,s,f)+'/>'
  case 'Arc':{
   const a0=num(a.startAngle),a1=num(a.endAngle),d=((a1-a0)%360+360)%360;
   if(d<.000001)return '';
   const rx=num(a.width)/2,ry=num(a.height)/2,cx=num(a.centerX),cy=num(a.centerY),p=point(cx,cy,rx,ry,a0),q=point(cx,cy,rx,ry,a1);
   return '<path d="M'+p.map(fm).join(' ')+' A'+fm(rx)+' '+fm(ry)+' 0 '+(d>180?1:0)+' 1 '+q.map(fm).join(' ')+'"'+style(e,s,f)+'/>'
  }
  default:return ''
 }
}
function kids(e,s,f){return e.c.filter(x=>!['Transform','Variant','Localization','DefaultProviderPolicy','BoundingRoundBox','BoundingBox','Stroke','Fill','Expressions','Metadata','UserConfigurations'].includes(x.t)).map(x=>render(x,s,f)).join('')}
for(const f of fixtures){
 filters.clear();gradients.length=0;const body=render(ast,state(f),f);
 if(/="(?:NaN|Infinity|undefined)"/.test(body))throw Error('invalid rendered coordinate '+f.name)
 if(f.name){
  const defs='<defs><clipPath id="dialclip"><circle cx="240" cy="240" r="240"/></clipPath>'+gradients.join('')+Array.from(filters,([c,id])=>'<filter id="'+id+'" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB"><feFlood flood-color="'+c+'"/><feComposite in2="SourceGraphic" operator="in"/></filter>').join('')+'</defs>';
  fs.writeFileSync(path.join(out,f.name+'.svg'),'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="960" viewBox="0 0 480 480">'+defs+'<g clip-path="url(#dialclip)">'+body.replace(/ href=/g,' xlink:href=')+'</g></svg>')
 }
}
console.log('Native WFF model rendered or exercised',fixtures.length,'fixtures using',cache.size,'unique expressions.')
