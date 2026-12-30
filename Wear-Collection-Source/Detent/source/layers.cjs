// SPDX-License-Identifier: GPL-3.0-or-later
// Render independent WFF sprites using the authored Detent renderer. Original
// concept source is kept verbatim; private drawing primitives are exposed only
// in an in-memory module for deterministic generation.
const fs=require('node:fs'), path=require('node:path'), Module=require('node:module')
const original=path.resolve(__dirname,'concept/Detent.cjs')
const req=Module.createRequire(original)
const {createCanvas,Path2D}=req('@napi-rs/canvas')
const m=new Module(original,module); m.filename=original; m.paths=Module._nodeModulePaths(path.dirname(original))
m._compile(fs.readFileSync(original,'utf8')+'\nmodule.exports.parts={palettes,plate,needle,lume,disc,ring,metal,band,shape,pivot,line,pin,box,vert,rad,cog,tooth,chamfer,gold,steel,D};\n',original)
const {draw,drive,parts:P}=m.exports
const N=2400, S=N/480
const {palettes,plate,needle,lume,disc,ring,metal,band,shape,pivot,line,pin,box,vert,rad,cog,tooth,chamfer,gold,steel,D}=P
const {sin,cos,PI,round}=Math
const out=process.argv[2] || path.resolve(__dirname,'../res/drawable-nodpi')
fs.mkdirSync(out,{recursive:true})
const sprites=new Map()
function asset(name,x,y,w,h,fn) {
  const big=createCanvas(w*S,h*S), c=big.getContext('2d')
  c.scale(S,S);c.translate(240-x,240-y)
  fn(c)
  const small=createCanvas(w,h), q=small.getContext('2d')
  q.imageSmoothingEnabled=true;q.imageSmoothingQuality='high'
  q.drawImage(big,0,0,w,h)
  fs.writeFileSync(path.join(out,name+'.png'),small.toBuffer('image/png'))
  sprites.set(name,{canvas:small,x,y,w,h})
}
function plateFrame(c,p){plate(c,N,p)}
function chrome(c){
  ring(c,229.5,9.3,metal(c,238));ring(c,231,4.3,'#111619ba')
  ring(c,228,1.1,'#292f34');ring(c,224,1.1,'#050709');ring(c,234,1,'#969799')
}
function teeth(c){
  for(let i=0;i<60;i++)pivot(c,0,0,i*6,()=>{
    shape(c,tooth,band(c,-8,-219,9,-222,['#747a80','#3b4349','#202427','#454c53']))
    shape(c,chamfer,'rgba(233,240,242,'+(0.29+0.19*sin((i*6+38)*D))+')',1.2)
    line(c,-5,-212,4.7,-212,'#858d92',1.2)
  })
}
function orange(c,p){
  shape(c,tooth,p.accent);shape(c,chamfer,p.accent,1.2)
  shape(c,'M-12 -233L12 -233L11 -223L0 -204L-11 -223Z',p.accent)
  line(c,-10,-232,10,-232,'#ffcc93',1.6);disc(c,0,-224,3.1,'#491e11')
}
function leverBed(c){
 const bed='M-49 174Q-44 158 -26 156L10 148L24 177L25 205L-27 197Q-54 191 -49 174Z'
 shape(c,bed,'#515b60',2);shape(c,bed,'#070a0e')
}
function returnSpring(c,lift){
 const q=-24*lift*D, sx=-38+40*cos(q)-19*sin(q),sy=177+40*sin(q)+19*cos(q)
 shape(c,'M-22 160Q-7 '+(168-8*lift)+' '+sx+' '+sy,'#c69755',2.1)
}
function pawl(c){
 pivot(c,-38,177,0,()=>{
   shape(c,'M-7 -3L13 -31L26 -28L7 2Z',band(c,-4,-16,15,-4))
   line(c,2,-7,16,-26,'#262a2f',2)
   const d='M-6 -3Q0 -14 8 -4L43 20L51 25L48 41L46 41L41 32L3 8Q-10 4 -6 -3Z'
   shape(c,d,'#06090a',3);shape(c,d,band(c,17,4,6,22))
   line(c,8,3,38,24,'#1a2226',3)
   shape(c,'M43 31L50 31L48 41L46 41Z',band(c,43,0,50,0,gold));pin(c,0,0,6.5,32)
 })
}
function cavity(c){
 c.save();c.translate(0,103)
 disc(c,0,0,65,'#090b0c');ring(c,64,2.2,metal(c,65));ring(c,60.8,4.2,'#3d464d');ring(c,58.9,1.4,'#06090a')
 c.beginPath();c.arc(0,0,58.6,0,2*PI);c.clip()
 disc(c,0,0,59,rad(c,-15,-10,65,[[0,'#444950'],[0.75,'#15191d'],[1,'#060708']]))
 c.restore()
}
function spring(c,beat){
 c.save();c.translate(0,103);c.beginPath()
 for(let i=0;i<=245;i++){const u=i/245,r=35-27*u,a=PI*12*u+beat*D*u;c.lineTo(sin(a)*r,-cos(a)*r)}
 c.strokeStyle='#859098';c.lineWidth=1.15;c.stroke();c.restore()
}
function rim(c){
 c.save();c.translate(0,103)
 ring(c,46.4,10,'#0a0b0d');ring(c,46,7.5,metal(c,49,gold));ring(c,49.5,0.95,'#f7d39d');ring(c,42.4,0.75,'#fbe0aa')
 c.restore()
}
function spokes(c){
 c.save();c.translate(0,103)
 for(let i=0;i<4;i++)pivot(c,0,0,90*i,()=>{
   shape(c,'M-6 0L-3.2 -39L-6 -43L6 -43L3.2 -39L6 0Z',band(c,-5,0,5,0,gold))
   box(c,-6,-52,12,7,1.3,band(c,-6,0,6,0,gold));disc(c,0,-46,2.8,'#4d290f');disc(c,0,-46,1.65,'#fff3c8');disc(c,32.5,-32.5,1.9,'#261f16')
 });c.restore()
}
function bridge(c){
 c.save();c.translate(0,103)
 const d='M-76 -11L-30 -8L-15 -9Q0 -26 15 -9L30 -8L76 -11L76 11L30 8L15 9Q0 26 -15 9L-30 8L-76 11Z'
 shape(c,d,'#080b10',4);shape(c,d,band(c,-73,-20,73,20));shape(c,d,'#abb0b4',1.2)
 shape(c,'M-75 -8L-18 -5L-18 5L-75 8Z',vert(c,-8,8,[[0,'#4d565d'],[1,'#1c242b']]))
 shape(c,'M75 -8L18 -5L18 5L75 8Z',vert(c,-8,8,[[0,'#4d565d'],[1,'#1c242b']]))
 for(let side of [-1,1])pin(c,side*67,0,7.4,56*side)
 disc(c,0,0,13,'#101315');ring(c,9.4,4,metal(c,11,gold))
 disc(c,0,0,6.6,rad(c,-3,-3,10,[[0,'#ffc1d8'],[0.35,'#a20a43'],[0.7,'#390318'],[1,'#fa2961']]))
 disc(c,0,0,2.1,'#e6cec7');c.restore()
}
function hub(c,p,ambient){
 if(ambient){disc(c,0,0,8,p.night);disc(c,0,0,4,'#000');return}
 disc(c,0,0,13.6,'#0a0c0e');disc(c,0,0,12,metal(c,12));disc(c,0,0,7.7,'#14191a')
 ring(c,6.5,1.2,p.accent);disc(c,0,0,3,metal(c,3))
}
asset('ring_chrome',0,0,480,480,chrome)
asset('ring_teeth',0,0,480,480,teeth)
asset('lever_bed',188,386,80,61,leverBed)
asset('lever_pin',244,406,16,16,c=>pin(c,12,174,5,32))
asset('lever_pawl',192,383,70,78,pawl)
for(let i=0;i<=16;i++)asset('return_'+i,214,383,44,57,c=>returnSpring(c,i/16))
asset('cavity',173,276,134,134,cavity)
asset('cog_left',174,288,56,56,c=>cog(c,-38,76,26,24,0))
asset('cog_right',246,339,62,62,c=>cog(c,37,130,29,27,0))
asset('spring_back',198,301,84,84,c=>disc(c,0,103,40,'#15181dee'))
for(let i=0;i<=24;i++)asset('spring_'+i,203,306,74,74,c=>spring(c,-72+i*6))
asset('rim',187,290,106,106,rim)
asset('spokes',186,289,108,108,spokes)
asset('bridge',160,323,160,40,bridge)
for(let i=0;i<palettes.length;i++){
 const p=palettes[i]
 asset('plate_'+i,0,0,480,480,c=>plateFrame(c,p))
 asset('mark_'+i,225,5,30,33,c=>orange(c,p))
 asset('hour_'+i,219,110,42,163,c=>needle(c,0,true,false,p))
 asset('minute_'+i,224,43,32,230,c=>needle(c,0,false,false,p))
 asset('hub_'+i,225,225,30,30,c=>hub(c,p,false))
 asset('aod_'+i,0,0,480,480,c=>{disc(c,0,0,241,'#000');lume(c,p)})
 asset('aod_hour_'+i,221,111,38,157,c=>needle(c,0,true,true,p))
 asset('aod_minute_'+i,226,44,28,225,c=>needle(c,0,false,true,p))
 asset('aod_hub_'+i,231,231,18,18,c=>hub(c,p,true))
}
// Host compositor uses the exact generated sprites/pivots and WFF expressions.
function render(time,theme,ambient){
 const cv=createCanvas(480,480),c=cv.getContext('2d')
 c.beginPath();c.arc(240,240,240,0,2*PI);c.clip()
 c.fillStyle='#000';c.fillRect(0,0,480,480)
 function img(name,ang=0,px=240,py=240){
  const a=sprites.get(name);c.save();c.translate(px,py);c.rotate(ang*D);c.drawImage(a.canvas,a.x-px,a.y-py);c.restore()
 }
 const {beat,lift,step,train}=drive(time)
 if(!ambient){
   img('plate_'+theme);img('ring_chrome');img('ring_teeth',(step%1)*6);img('mark_'+theme,step*6)
   img('lever_bed');img('return_'+round(lift*16));img('lever_pin');img('lever_pawl',-24*lift,202,417)
   img('cavity');c.save();c.beginPath();c.arc(240,343,58.6,0,2*PI);c.clip()
   img('cog_left',(train%24)*15,202,316);img('cog_right',-(train%27)*360/27,277,370)
   img('spring_back');img('spring_'+round((beat+72)/6));img('rim');img('spokes',beat,240,343)
   c.restore();img('bridge')
   img('hour_'+theme,time/120);img('minute_'+theme,time/10);img('hub_'+theme)
 }else{
   const t=time-time%60
   img('aod_'+theme);img('aod_hour_'+theme,t/120);img('aod_minute_'+theme,t/10);img('aod_hub_'+theme)
 }
 return cv
}
function direct(time,theme,ambient){
 const big=createCanvas(N,N);draw(big.getContext('2d'),N,{time,theme,ambient,zoom:0})
 const small=createCanvas(480,480),c=small.getContext('2d');c.imageSmoothingQuality='high';c.drawImage(big,0,0,480,480);return small
}
const fixture=36518.293
for(let i=0;i<3;i++){
 const cv=render(fixture,i,false)
 // Keep the full-size catalogue picker preview separately. Native option
 // icons are actual small, palette-specific source renders instead of
 // decoding/exporting two redundant full-size previews.
 if(i===0)fs.writeFileSync(path.join(out,'preview.png'),render(48818,0,false).toBuffer('image/png'))
 const icon=createCanvas(192,192),ic=icon.getContext('2d')
 ic.imageSmoothingEnabled=true;ic.imageSmoothingQuality='high'
 ic.drawImage(cv,0,0,192,192)
 fs.writeFileSync(path.join(out,'editor_palette_'+['carbon','atlantic','moss'][i]+'.png'),icon.toBuffer('image/png'))
}
if(process.env.DETENT_QA){
 const qa=process.env.DETENT_QA;fs.mkdirSync(qa,{recursive:true})
 for(let i=0;i<3;i++)for(let ambient of [0,1])for(let t of [fixture,36509.885,36510.293]){
   const tag=i+'_'+ambient+'_'+t
   fs.writeFileSync(path.join(qa,tag+'_native.png'),render(t,i,ambient).toBuffer('image/png'))
   fs.writeFileSync(path.join(qa,tag+'_concept.png'),direct(t,i,ambient).toBuffer('image/png'))
 }
}
const geometry=Object.fromEntries([...sprites].map(([name,a])=>[name,[a.x,a.y,a.w,a.h]]))
fs.writeFileSync(path.join(out,'geometry.json'),JSON.stringify(geometry,null,2)+'\n')
