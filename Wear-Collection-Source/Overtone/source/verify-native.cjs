// SPDX-License-Identifier: GPL-3.0-or-later
const fs=require('fs'),path=require('path');
const {createCanvas,loadImage}=require('@napi-rs/canvas');
const {draw,metadata,pointAt,geometry,activeGeometry}=require('./assets.cjs');
const scene=JSON.parse(fs.readFileSync(process.argv[2])),assets=process.argv[3],out=process.argv[4];
const assert=require('assert/strict');
const fmt=['violet','azure','crimson'];const model=metadata();const datas=['BATTERY_PERCENT','SECOND','SECOND_MILLISECOND','HOUR_0_23','MINUTE','DAY_OF_WEEK','DAY','MONTH','CONFIGURATION.palette'];
const evaluators=new Map();
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),rad=x=>x*Math.PI/180;
function ev(expr,ctx){
 if(!evaluators.has(expr)){
   const js=expr.replace(/\[([^\]]+)\]/g,(_,key)=>{assert(datas.includes(key),key);return `S[${JSON.stringify(key)}]`});
   evaluators.set(expr,new Function('S','clamp','rad','sin','cos','floor','min','max',`return (${js})`))
 }
 return evaluators.get(expr)(ctx,clamp,rad,Math.sin,Math.cos,Math.floor,Math.min,Math.max)
}
const kids=(node,tag)=>node.children.filter(x=>x.tag===tag),one=(node,tag)=>kids(node,tag)[0];
function props(node,ctx,ambient){
 const a={...node.a};
 for(const t of kids(node,'Transform'))a[t.a.target]=ev(t.a.value,ctx);
 if(ambient)for(const v of kids(node,'Variant'))if(v.a.mode==='AMBIENT')a[v.a.target]=Number(v.a.value);
 return a
}
function transform(c,a){const x=Number(a.x||0),y=Number(a.y||0),w=Number(a.width||0),h=Number(a.height||0);
 const px=Number(a.pivotX??0.5)*w,py=Number(a.pivotY??0.5)*h;
 c.translate(x+px,y+py);c.rotate(Number(a.angle||0)*Math.PI/180);
 c.scale(Number(a.scaleX??1),Number(a.scaleY??1));c.translate(-px,-py);c.globalAlpha*=Number(a.alpha??255)/255
}
function paint(col){return col.length===9?'#'+col.slice(3)+col.slice(1,3):col;}
const imageCache=new Map();const tintCache=new Map();
async function image(name,tint){
 if(!imageCache.has(name))imageCache.set(name,await loadImage(path.join(assets,name+'.png')));
 const im=imageCache.get(name);if(!tint)return im;
 const key=name+'@'+tint;
 if(!tintCache.has(key)){const cv=createCanvas(im.width,im.height),c=cv.getContext('2d');c.drawImage(im,0,0);c.globalCompositeOperation='source-in';c.fillStyle=paint(tint);c.fillRect(0,0,im.width,im.height);tintCache.set(key,cv)}
 return tintCache.get(key)
}
async function render(node,c,ctx,ambient,tint=null,stat=null){
 const a=props(node,ctx,ambient);
 if(Number(a.alpha??255)<=0)return;
 if(node.tag==='Condition'){
   const expr=Object.fromEntries(one(node,'Expressions').children.map(x=>[x.a.name,x.text]));
   for(const v of kids(node,'Compare'))if(ev(expr[v.a.expression],ctx)){await render(v,c,ctx,ambient,tint,stat);break}return
 }
 if(node.tag==='ComplicationSlot')return; // EMPTY default, optional provider intentionally not simulated.
 if(node.tag==='Group'){
   c.save();transform(c,a);for(const ch of node.children)await render(ch,c,ctx,ambient,a.tintColor||tint,stat);c.restore();return
 }
 if(node.tag==='PartImage'){
    const im=await image(one(node,'Image').a.resource,a.tintColor||tint);c.save();transform(c,a);
    c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';c.drawImage(im,0,0,Number(a.width),Number(a.height));c.restore();
    if(stat&&one(node,'Image').a.resource.startsWith('wave_'))stat.waves.push({resource:one(node,'Image').a.resource,x:Number(a.x),y:Number(a.y),alpha:Number(a.alpha??255)});
    return
 }
 if(node.tag==='PartDraw'){
   c.save();transform(c,a);if(a.blendMode==='SCREEN')c.globalCompositeOperation='screen';
   for(const shape of kids(node,'Line')){
     const s=props(shape,ctx,ambient),stroke=one(shape,'Stroke'),st=props(stroke,ctx,ambient);
     const l=one(stroke,'LinearGradient'),r=one(stroke,'RadialGradient');
     if(l||r){const g=props(l||r,ctx,ambient);const gr=l?c.createLinearGradient(+g.startX,+g.startY,+g.endX,+g.endY):c.createRadialGradient(+g.centerX,+g.centerY,0,+g.centerX,+g.centerY,+g.radius);
       g.colors.split(' ').map(paint).forEach((co,i)=>gr.addColorStop(Number(g.positions.split(' ')[i]),co));c.strokeStyle=gr;
     }else c.strokeStyle=paint(st.color);
     c.lineWidth=Number(st.thickness);c.lineCap=st.cap.toLowerCase();
     c.beginPath();c.moveTo(+s.startX,+s.startY);c.lineTo(+s.endX,+s.endY);c.stroke();
     if(stat)stat.lines.push([+s.startX,+s.startY,+s.endX,+s.endY]);
   }
   for(const shape of kids(node,'Rectangle')){
     const s=props(shape,ctx,ambient);c.fillStyle=paint(one(shape,'Fill').a.color);c.fillRect(+s.x,+s.y,+s.width,+s.height)
   }
   c.restore();return
 }
 for(const child of node.children)await render(child,c,ctx,ambient,tint,stat);
}
function ctx(theme,battery,time,date){
 return {BATTERY_PERCENT:battery,SECOND:Math.floor(time%60),SECOND_MILLISECOND:time%60,HOUR_0_23:Math.floor(time/3600)%24,MINUTE:Math.floor(time/60)%60,
 DAY_OF_WEEK:date.getUTCDay()+1,DAY:date.getUTCDate(),MONTH:date.getUTCMonth()+1,'CONFIGURATION.palette':fmt[theme]}
}
const dFmt=(date)=>['SUN','MON','TUE','WED','THU','FRI','SAT'][date.getUTCDay()]+' '+date.getUTCDate()+' '+['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'][date.getUTCMonth()];
function selected(node,ctx,ambient,tag,visit,rasterGroup=null){
 const a=props(node,ctx,ambient);if(Number(a.alpha??255)<=0)return;
 if(node.tag==='Condition'){const ex=Object.fromEntries(one(node,'Expressions').children.map(x=>[x.a.name,x.text]));
  for(const v of kids(node,'Compare'))if(ev(ex[v.a.expression],ctx)){selected(v,ctx,ambient,tag,visit,rasterGroup);break}return}
 if(node.tag==='ComplicationSlot')return;
 if(node.tag==='Group' && (a.name||'').startsWith('Pose raster ')){
   assert.equal(+a.pivotX,0);assert.equal(+a.pivotY,0);
   assert(Math.abs(+a.width * +a.scaleX-model.side)<1e-5);
   assert(Math.abs(+a.height * +a.scaleY-model.side)<1e-5);
   rasterGroup=a;
 }
 if(node.tag===tag){
   if(tag==='PartImage' && rasterGroup && one(node,'Image')?.a.resource.startsWith('wave_')){
      assert.equal(+a.width,model.pix);assert.equal(+a.height,model.pix);
      assert.equal(+a.pivotX,0);assert.equal(+a.pivotY,0);
      visit(node,{...a,x:+rasterGroup.x + +a.x * +rasterGroup.scaleX,
          y:+rasterGroup.y + +a.y * +rasterGroup.scaleY});
   } else visit(node,a);
 }
 for(const ch of node.children)selected(ch,ctx,ambient,tag,visit,rasterGroup);
}
function cubic(curves){
 let start=curves[0];return curves.slice(1).map(v=>{let p=[start,v.slice(0,2),v.slice(2,4),v.slice(4,6)];start=v.slice(4,6);return p})
}
function bezier(p,t){const u=1-t,w=[u*u*u,3*u*u*t,3*u*t*t,t*t*t];return [0,1].map(i=>p.reduce((acc,xy,j)=>acc+xy[i]*w[j],0))}
async function run(){
  let maxAnchorError=0,maxSegmentError=0,maxWeightError=0,maxCoreError=0,states=0,aodSamples=0,coreSamples=0,digitChecks=0,dateChecks=0;
  const date=new Date('2026-12-28T00:00:00Z');
  // Actual emitted native transforms, not a separate implementation. Every battery percent;
  // sample 60 distinct phases at fractional seconds to cover every interpolation interval.
  for(let t=0;t<3;t++)for(let b=0;b<=100;b++){
    const amb=ctx(t,b,38100,date),coords=[];
    selected(scene,amb,true,'Line',(node,a)=>coords.push([+a.startX,+a.startY,+a.endX,+a.endY]));
    let j=0;for(const curve of geometry(b/100))for(const p of cubic(curve.points))for(let k=0;k<18;k++){
      const want=[...bezier(p,k/18),...bezier(p,(k+1)/18)],got=coords[j++];
      assert(got,'missing segment');for(let n=0;n<4;n++)maxSegmentError=Math.max(maxSegmentError,Math.abs(got[n]-want[n]));
    }assert.equal(coords.length,j);aodSamples+=j;
    for(let s=0;s<60;s++){
      const sec=s+.37,c=ctx(t,b,38100+sec,date),got=[];
      selected(scene,c,false,'PartImage',(node,a)=>{const r=one(node,'Image').a.resource;if(r.startsWith('wave_'))got.push({r,a})});
      assert(got.length>=1&&got.length<=4);
      const anchor=pointAt(b/100);let ws=[1],last=0;
      for(const [i,{r,a}] of got.entries()){
       const bn=Number(r.split('_')[2]),point=pointAt(bn/(model.batteryBins-1));
       maxAnchorError=Math.max(maxAnchorError,Math.abs(+a.x+model.guard+point[0]-anchor[0]),Math.abs(+a.y+model.guard+point[1]-anchor[1]));
      }
      const weights=Array(got.length).fill(0);let remain=1;
      for(let i=got.length-1;i>=0;i--){const a=Number(got[i].a.alpha??255)/255;weights[i]=a*remain;remain*=1-a}
      const b0=Math.min(Math.floor(b/10),9),p0=Math.floor(sec/5),bf=(b-b0*10)/10,pf=(sec-p0*5)/5;
      const ids=[[b0,p0],[b0,(p0+1)%12],[b0+1,p0],[b0+1,(p0+1)%12]];
      const expected=[(1-bf)*(1-pf),(1-bf)*pf,bf*(1-pf),bf*pf];
      const actual=Object.fromEntries(got.map((v,i)=>[v.r,weights[i]]))
      for(let k=0;k<4;k++){
        const [bi,pi]=ids[k],name=`wave_${t}_${String(bi).padStart(2,'0')}_${String(pi).padStart(2,'0')}`;
        maxWeightError=Math.max(maxWeightError,Math.abs((actual[name]??0)-expected[k]));
      }
      assert(Object.keys(actual).every(r=>ids.some(([bi,pi])=>r===`wave_${t}_${String(bi).padStart(2,'0')}_${String(pi).padStart(2,'0')}`)));
      if(t===0&&s%5===0){
        const coords=[];selected(scene,c,false,'Line',(node,a)=>coords.push([+a.startX,+a.startY,+a.endX,+a.endY]));
        let j=0;for(const p of cubic(activeGeometry(b/100,sec*Math.PI/30)))for(let k=0;k<24;k++){
          const want=[...bezier(p,k/24),...bezier(p,(k+1)/24)],got=coords[j++];
          assert(got,'missing active core segment');for(let n=0;n<4;n++)maxCoreError=Math.max(maxCoreError,Math.abs(got[n]-want[n]));
        }assert.equal(coords.length,j);coreSamples+=j;
      }
      states++;
    }
  }
  assert(maxAnchorError<1e-6);assert(maxSegmentError<1e-6);assert(maxCoreError<1e-6);assert(maxWeightError<.008);
  // Real clock selects all 1440 four-digit values, and date selectors every date in one leap year.
  for(let t=0;t<1440;t++){
    const c=ctx(0,72,t*60,date),digits=[];selected(scene,c,false,'PartImage',(node,a)=>{const r=one(node,'Image').a.resource;if(r.startsWith('digit_'))digits.push(r.split('_').at(-1))});
    assert.equal(digits.join(''),String(Math.floor(t/60)).padStart(2,'0')+String(t%60).padStart(2,'0'));digitChecks++
  }
  for(let d=0;d<366;d++){
    const date=new Date(Date.UTC(2028,0,1+d)),c=ctx(0,72,38100,date),got=[];
    selected(scene,c,false,'PartImage',(node,a)=>{const r=one(node,'Image').a.resource;if(r.startsWith('date_')){const parts=r.split('_');got.push(model.tokens[parts[1]][+parts[2]].text)}});
    assert.equal(got.join(' '),dFmt(date));dateChecks++;
  }
  // Exact authorial fixtures at all palettes, additional intermediate charge/time points.
  const fixtures=[];
  for(let t=0;t<3;t++)for(const ambient of [0,1])fixtures.push({t,b:72,time:38100,ambient,date});
  for(const b of [0,10,37,50,100])for(const ambient of [0,1])fixtures.push({t:0,b,time:38102.5,ambient,date});
  fixtures.push({t:2,b:89,time:86398.25,ambient:0,date:new Date('2028-02-09T00:00:00Z')});
  for(const f of fixtures){
    const cv=createCanvas(480,480),c=cv.getContext('2d');c.beginPath();c.arc(240,240,240,0,Math.PI*2);c.clip();c.fillStyle='#000000';c.fillRect(0,0,480,480);
    const state=ctx(f.t,f.b,f.time,f.date);
    await render(one(scene,'Scene'),c,state,f.ambient===1);
    const orig=createCanvas(480,480);draw(orig.getContext('2d'),480,{time:f.time,battery:f.b/100,theme:f.t,ambient:f.ambient,date:dFmt(f.date),detail:52});
    const name=`${fmt[f.t]}_${f.b}_${(f.time%60).toFixed(2).replace('.','_')}_${f.ambient?'aod':'active'}`;
    fs.writeFileSync(path.join(out,name+'-native.png'),cv.toBuffer('image/png'));fs.writeFileSync(path.join(out,name+'-original.png'),orig.toBuffer('image/png'));
  }
  fs.writeFileSync(path.join(out,'math.json'),JSON.stringify({activeBatteryPhaseStates:states,ambientSegments:aodSamples,clockMinuteValues:digitChecks,leapYearDates:dateChecks,maxAnchorError,maxAmbientSegmentEndpointError:maxSegmentError,activeCoreSegments:coreSamples,maxActiveCoreSegmentEndpointError:maxCoreError,maxCompositingWeightError:maxWeightError,rasterNote:'Host simulation of emitted WFF XML; not Wear OS hardware.'},null,2));
}
run().catch(e=>{console.error(e);process.exitCode=1});
