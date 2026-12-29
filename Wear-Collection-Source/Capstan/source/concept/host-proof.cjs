// SPDX-License-Identifier: GPL-3.0-or-later
// Deliberately limited, trusted-source host-only WFF renderer. It cannot attest OEM rendering.
const {createCanvas,loadImage}=require('@napi-rs/canvas'), fs=require('node:fs'), path=require('node:path');
const {draw,times}=require('./studio.cjs');
const root=process.argv[2],out=process.argv[3],xml=JSON.parse(fs.readFileSync(0,'utf8'));
const all=[];function walk(n){all.push(n);n.children.forEach(walk)}walk(xml);
const refs=new Map;for(const n of all)for(const c of n.children)if(c.tag==='Reference')refs.set(c.a.name,[n,c.a.source,c.a.defaultValue]);
const funcs={floor:Math.floor,ceil:Math.ceil,round:Math.round,acos:Math.acos,cos:Math.cos,sin:Math.sin,abs:Math.abs,sqrt:Math.sqrt,pow:Math.pow,deg:x=>x*180/Math.PI,rad:x=>x*Math.PI/180,clamp:(v,a,b)=>Math.min(b,Math.max(a,v))};
const compiled=new Map(),ims=new Map, tinted=new Map;
function formula(expr,resolve){let f=compiled.get(expr);if(!f){f=new Function('R',...Object.keys(funcs),'return ('+expr.replace(/\[([A-Za-z0-9_.]+)\]/g,(_,n)=>'R('+JSON.stringify(n)+')')+')');compiled.set(expr,f)}return f(resolve,...Object.values(funcs))}
function prop(n,key,resolve,mode,def){let v=n.a[key]??def;const tr=n.children.find(c=>c.tag==='Transform'&&c.a.target===key);if(tr)v=formula(tr.a.value,resolve);const variant=n.children.find(c=>c.tag==='Variant'&&c.a.target===key&&c.a.mode===mode);if(variant)v=variant.a.value;return v}
function num(n,k,R,mode,d=0){return Number(prop(n,k,R,mode,d))}
function color(v,R){return v.startsWith('[')?R(v.slice(1,-1)):v.length===9?'#'+v.slice(3)+v.slice(1,3):v}
async function main(){
 for(const n of all)if(n.tag==='Image'&&!n.a.resource.startsWith('[')&&!ims.has(n.a.resource))ims.set(n.a.resource,await loadImage(path.join(root,'res/drawable-nodpi',n.a.resource+'.png')));
 const states=[{time:times.Capstan,name:'hero'},{time:6*3600,name:'opposition'},{time:12*3600,name:'convergence'},{time:2*3600+53*60+42,name:'topology'}];
 const stats=[];
 for(const state of states)for(const ambient of [false,true]){
 const mode=ambient?'AMBIENT':'ACTIVE',t=state.time,h=Math.floor(t/3600)%24,m=Math.floor(t/60)%60,s=Math.floor(t)%60,ms=Math.round((t%1)*1000);
 const values={HOUR_0_23:h,MINUTE:m,SECOND:s,MILLISECOND:ms,DAY_OF_WEEK:2,DAY:28};
 const colors=xml.children.find(n=>n.tag==='UserConfigurations').children[0].children[0].a.colors.split(' ');
 colors.forEach((v,i)=>values['CONFIGURATION.palette.'+i]=v);
 const memo=new Map,stack=new Set;
 function R(n){if(n in values)return values[n];if(memo.has(n))return memo.get(n);if(n.startsWith('REFERENCE.')){let k=n.slice(10),r=refs.get(k);if(!r)throw Error('missing '+n);if(stack.has(n))throw Error('cycle '+n);stack.add(n);let v=Number(prop(r[0],r[1],R,mode,r[2]));if(!Number.isFinite(v))throw Error('nonfinite '+n);stack.delete(n);memo.set(n,v);return v}throw Error('missing '+n)}
 const cv=createCanvas(960,960),c=cv.getContext('2d');c.scale(2,2);c.beginPath();c.arc(240,240,240,0,2*Math.PI);c.clip();c.fillStyle='#000000';c.fillRect(0,0,480,480);
 const handled=new Set(['Group','PartDraw','PartImage']);
 function paint(n,c){
  if(n.tag==='ComplicationSlot')return;
  if(n.tag==='Condition'){let expr=n.children.find(c=>c.tag==='Expressions').children;for(let x of n.children.filter(x=>x.tag==='Compare')){if(formula(expr.find(e=>e.a.name===x.a.expression).text,R))x.children.forEach(y=>paint(y,c))}return}
  if(handled.has(n.tag)){
   let a=num(n,'alpha',R,mode,255);if(a<=0)return;c.save();c.globalAlpha*=a/255;
   let x=num(n,'x',R,mode),y=num(n,'y',R,mode),w=num(n,'width',R,mode),h=num(n,'height',R,mode),px=num(n,'pivotX',R,mode,.5)*w,py=num(n,'pivotY',R,mode,.5)*h;
   c.translate(x+px,y+py);c.rotate(num(n,'angle',R,mode)*Math.PI/180);c.scale(num(n,'scaleX',R,mode,1),num(n,'scaleY',R,mode,1));c.translate(-px,-py);
   if(n.tag==='PartImage'){
    const res=n.children.find(a=>a.tag==='Image').a.resource,im=ims.get(res),t=n.a.tintColor?color(n.a.tintColor,R):null;
    let src=im;if(t){let key=res+'|'+t;src=tinted.get(key);if(!src){src=createCanvas(im.width,im.height);let c2=src.getContext('2d');c2.drawImage(im,0,0);c2.globalCompositeOperation='source-in';c2.fillStyle=t;c2.fillRect(0,0,im.width,im.height);tinted.set(key,src);}}
    c.drawImage(src,0,0,w,h)
   }else n.children.forEach(x=>paint(x,c));
   c.restore();return;
  }
  if(['Line','Ellipse','Rectangle','Arc'].includes(n.tag)){
   const style=n.children.find(c=>c.tag==='Fill'||c.tag==='Stroke');if(!style)return;
   const col=color(style.a.color,R);if(col.endsWith('00')&&col.length===9)return;
   const get=(k,d)=>num(n,k,R,mode,d);
   c.beginPath();
   if(n.tag==='Line'){c.moveTo(get('startX'),get('startY'));c.lineTo(get('endX'),get('endY'));}
   if(n.tag==='Rectangle')c.rect(get('x'),get('y'),get('width'),get('height'));
   if(n.tag==='Ellipse')c.ellipse(get('x')+get('width')/2,get('y')+get('height')/2,get('width')/2,get('height')/2,0,0,Math.PI*2);
   if(n.tag==='Arc')c.ellipse(get('centerX'),get('centerY'),get('width')/2,get('height')/2,0,(get('startAngle')-90)*Math.PI/180,(get('endAngle')-90)*Math.PI/180);
   if(style.tag==='Fill'){c.fillStyle=col;c.fill()}else{c.strokeStyle=col;c.lineCap=(style.a.cap||'BUTT').toLowerCase();c.lineWidth=Number(style.a.thickness);c.stroke()}return;
  }
  if(n.tag==='Scene'||n.tag==='WatchFace')n.children.forEach(x=>paint(x,c));
 }
 paint(xml,c);
 const candidate=createCanvas(480,480);candidate.getContext('2d').drawImage(cv,0,0,480,480);
 const original=createCanvas(480,480);draw(original.getContext('2d'),480,{time:t,face:'Capstan',ambient:ambient?1:0,weekday:'MON',date:28});
 const a=candidate.data(),b=original.data();let sum=0,n=0;for(let i=0;i<a.length;i+=4)if(b[i+3]===255){for(let k=0;k<3;k++)sum+=Math.abs(a[i+k]-b[i+k]);n+=3;}
 const key=state.name+(ambient?'-aod':'-active');fs.writeFileSync(path.join(out,key+'-native-host.png'),candidate.toBuffer('image/png'));fs.writeFileSync(path.join(out,key+'-original.png'),original.toBuffer('image/png'));stats.push({key,meanAbsoluteRGB:sum/n});
 }
 fs.writeFileSync(path.join(out,'host-proof-stats.json'),JSON.stringify(stats,null,2));console.log(stats);
}
main().catch(e=>{console.error(e);process.exit(1)})
