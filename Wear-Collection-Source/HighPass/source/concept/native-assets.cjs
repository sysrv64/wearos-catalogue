// SPDX-License-Identifier: GPL-3.0-or-later
// Isolate exact original High Pass artwork into small, independent native layers.
const {createCanvas}=require('@napi-rs/canvas');
const {init,draw,dial,hand,hands,trail,trace,sample,walker,disc,lettering,poly}=require('./studio.cjs');
const fs=require('node:fs'), path=require('node:path');
const root=process.argv[2], terrain=process.argv[3], assetDir=path.join(root,'res/drawable-nodpi');
fs.mkdirSync(assetDir,{recursive:true});fs.mkdirSync(path.join(root,'previews'),{recursive:true});
const bounds={}, layers=new Map();
const red='#ff342e',shadow='#550a0a',tau=Math.PI*2;
const x=u=>u<=30?74+167*u/30:241+165*(u-30)/30;
function surface(scale=1){return createCanvas(480*scale,480*scale)}
function clipped(c,fn){c.save();c.beginPath();c.arc(240,240,240,0,tau);c.clip();fn(c);c.restore()}
function write(name,c,force=false,resource=true,scale=1){
 const size=480*scale,ctx=c.getContext('2d'),d=ctx.getImageData(0,0,size,size).data;
 let l=size,t=size,r=-1,b=-1;
 if(!force){for(let j=0;j<size;j++)for(let i=0;i<size;i++)if(d[(j*size+i)*4+3]){l=Math.min(l,i);t=Math.min(t,j);r=Math.max(r,i);b=Math.max(b,j);}}
 if(force||r<0){l=0;t=0;r=480;b=480;}else{l=Math.max(0,Math.floor(l/scale)-1);t=Math.max(0,Math.floor(t/scale)-1);r=Math.min(480,Math.ceil((r+1)/scale)+1);b=Math.min(480,Math.ceil((b+1)/scale)+1);}
 const crop=createCanvas((r-l)*scale,(b-t)*scale);crop.getContext('2d').drawImage(c,-l*scale,-t*scale);
 if(resource){bounds[name]=[l,t,r,b];layers.set(name,crop);fs.writeFileSync(path.join(assetDir,name+'.png'),crop.toBuffer('image/png'))}
 return crop
}
function image(name,fn,force=false,scale=1){let c=surface(scale),ctx=c.getContext('2d');ctx.scale(scale,scale);fn(ctx);return write(name,c,force,true,scale)}
function segment(c,start,end,col,w){c.lineCap='round';c.lineJoin='round';trace(c,x(start/2),x(end/2),col,w)}
const intervals=[];
function partition(l,r,pl=null,pr=null){intervals.push({l,r,pl,pr});if(r-l>1){let m=Math.floor((l+r)/2);partition(l,m,l,r);partition(m,r,l,r)}}
partition(0,120);
function paint(c,name,tint=null,ang=null,dx=0,dy=0,cx=240,cy=240){
 const a=layers.get(name),[l,t,r,b]=bounds[name];c.save();c.translate(dx,dy);
 if(ang!==null){c.translate(cx,cy);c.rotate(ang);c.translate(-cx,-cy);}
 if(tint){const z=createCanvas(a.width,a.height),q=z.getContext('2d');q.drawImage(a,0,0);q.globalCompositeOperation='source-in';q.fillStyle=tint;q.fillRect(0,0,z.width,z.height);c.drawImage(z,l,t,r-l,b-t);}
 else c.drawImage(a,l,t,r-l,b-t);
 c.restore();
}
function smooth(d){d=Math.max(0,Math.min(1,d));return d*d*(3-2*d)}
function proof(time,ambient,file,accent=red,dark=shadow,arrow='#ff5449'){
 const canvas=surface(), c=canvas.getContext('2d'),w=walker(time),u=w.forward?w.sec:60-w.sec;
 clipped(c,()=>{
  paint(c,ambient?'hp_ambient':'hp_plate');
  if(!ambient){
   for(const z of intervals){const visible=w.forward?z.r<=2*u&&(z.pr===null||z.pr>2*u):z.l>=2*u&&(z.pl===null||z.pl<2*u);if(visible){paint(c,'hp_shadow_'+z.l+'_'+z.r,dark);paint(c,'hp_route_'+z.l+'_'+z.r,accent);}}
   for(let i=0;i<=6;i++){let bx=x(i*10),by=sample(bx);disc(c,bx,by,i===3?5.4:3.8,'#131916');disc(c,bx,by,i===3?3.8:2.5,w.forward?bx<=w.x?accent:'#f7f7f3':bx>=w.x?accent:'#f7f7f3')}
   if(w.sec<.8){c.save();c.globalAlpha=1-smooth(w.sec/.8);paint(c,'hp_previous',accent);c.restore();}
   paint(c,'hp_digit_'+Math.floor(w.sec));
   paint(c,'hp_arrow',arrow,w.forward?0:Math.PI,0,0,240,370);
  }
  const live=ambient?Math.floor(time/60)*60:time;
  for(const [label,cycle] of [['hour',43200],['minute',3600]]){
   const a=tau*live/cycle;
   if(!ambient){for(let i=0;i<4;i++)paint(c,'hp_'+label+'_shadow'+i,null,a,1+i*.8,2+i*1.7)}
   paint(c,'hp_'+label+'_'+(ambient?'ambient':'active'),null,a);
  }
  paint(c,ambient?'hp_pin_ambient':'hp_pin_active');
  if(!ambient){
   // Exact x, y is the WFF's half-second interpolation, bounded by runtime test.
   const i=Math.min(119,Math.floor(u*2)),f=u*2-i;
   const y=sample(x(i*.5))*(1-f)+sample(x((i+1)*.5))*f;
   disc(c,w.x,y,10,'#020505ba');disc(c,w.x,y,8.1,'#ffffff');disc(c,w.x,y,5.7,accent);
  }
 });
 fs.writeFileSync(file,canvas.toBuffer('image/png'));
}
(async()=>{
 await init(terrain);
 image('hp_plate',c=>clipped(c,()=>{dial(c,false);c.lineCap='round';c.lineJoin='round';trace(c,74,406,'#071110af',4.5);trace(c,74,406,'#d6e0d9',1.9)}),true);
 image('hp_ambient',c=>clipped(c,()=>{dial(c,true);trail(c,0,true)}),true);
 for(const v of intervals){image('hp_shadow_'+v.l+'_'+v.r,c=>segment(c,v.l,v.r,'#fff',4.2));image('hp_route_'+v.l+'_'+v.r,c=>segment(c,v.l,v.r,'#fff',3.25))}
 image('hp_previous',c=>segment(c,0,120,'#fff',3));
 for(const [label,short] of [['hour',true],['minute',false]]){
  image('hp_'+label+'_active',c=>hand(c,0,short,false,'foreground'),false,3);
  image('hp_'+label+'_ambient',c=>hand(c,0,short,true),false,3);
  for(let i=0;i<4;i++)image('hp_'+label+'_shadow'+i,c=>{c.translate(-1-i*.8,-2-i*1.7);hand(c,0,short,false,'shadow'+i)},false,2)
 }
 image('hp_pin_active',c=>hands(c,0,false,'pin'));
 image('hp_pin_ambient',c=>hands(c,0,true,'pin'));
 for(let i=0;i<60;i++)image('hp_digit_'+i,c=>lettering(c,String(i).padStart(2,'0'),240,346,26,'#fafdfa',{face:'strong',width:49}));
 image('hp_arrow',c=>{c.translate(240,370);poly(c,[-13,-1.7,4,-1.7,4,-5.3,14,0,4,5.3,4,1.7,-13,1.7],'#fff')});
 const time=10*3600+8*60+47;
 proof(44386,false,path.join(assetDir,'preview.png'));
 proof(time,false,path.join(root,'previews/active.png'));
 proof(time,true,path.join(root,'previews/ambient.png'));
 proof(time+13.2,false,path.join(root,'previews/reversal.png'));
 proof(time,false,path.join(root,'previews/ice.png'),'#63d7ff','#16495b','#82dfff');
 const reference=surface();draw(reference.getContext('2d'),480,{time});fs.writeFileSync(path.join(root,'previews/original.png'),reference.toBuffer('image/png'));
 const ambientOriginal=surface();draw(ambientOriginal.getContext('2d'),480,{time,ambient:true});fs.writeFileSync(path.join(root,'previews/original-ambient.png'),ambientOriginal.toBuffer('image/png'));
 fs.writeFileSync(path.join(root,'bounds.json'),JSON.stringify(bounds,null,2)+'\n');
 fs.writeFileSync(path.join(root,'samples.json'),JSON.stringify(Array.from({length:121},(_,i)=>[x(i*.5),sample(x(i*.5))]))+'\n');
})().catch(e=>{console.error(e);process.exitCode=1});
