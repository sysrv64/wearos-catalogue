// SPDX-License-Identifier: GPL-3.0-or-later
// Reuse the original authored optical equations and exact outline/hand paths.
// Native WFF owns all live time, slot position, sweep and visibility.
const fs=require('node:fs'), path=require('node:path'), Module=require('node:module')
const original=path.join(__dirname,'concept/studio.cjs')
const {createCanvas}=Module.createRequire(original)('@napi-rs/canvas')
const m=new Module(original,module); m.filename=original;m.paths=Module._nodeModulePaths(path.dirname(original))
m._compile(fs.readFileSync(original,'utf8')+'\nmodule.exports.layers={illuminate,sweep,arrange,baton,ambientRing,haze,disc,lin,lettering};',original)
const {illuminate,sweep,arrange,baton,ambientRing,haze,disc,lin,lettering}=m.exports.layers
const out=path.resolve(process.argv[2]), D=path.join(out,'res/drawable-nodpi'), P=path.join(out,'previews')
fs.mkdirSync(D,{recursive:true}); fs.mkdirSync(P,{recursive:true})
const C=(w,h)=>createCanvas(w,h)
function save(name,w,h,fn){const im=C(w,h),c=im.getContext('2d');fn(c);fs.writeFileSync(path.join(D,name+'.png'),im.toBuffer('image/png'));return im}
let tiles={}
function put(name,w,h,fn){tiles[name]=save(name,w,h,fn);return tiles[name]}
const samples=[0,.25,.5,.75,1,1.25,1.5,1.75,...Array.from({length:58},(_,i)=>i+2)]
for(let i=0;i<samples.length;i++){let im=illuminate(420,sweep(samples[i]));put('verge_field_'+i,420,420,c=>c.drawImage(im,0,0))}
put('verge_ambient_ring',480,480,c=>ambientRing(c))
for(const aod of [false,true])for(const short of [false,true]){
 const name='verge_'+(aod?'aod_':'')+(short?'hour':'minute')
 put(name,48,255,c=>{c.translate(-216,-5);baton(c,0,short,aod)})
}
put('verge_hub_haze',140,140,c=>haze(c,70,70,70,'#090f1e90','#04081430','#1b277500'))
for(const aod of [false,true])put(aod?'verge_hub_aod':'verge_hub',28,28,c=>{disc(c,14,14,12.4,aod?'#b7c7df':'#fafcff');disc(c,14,14,7.1,'#050814')})
put('verge_label_haze',200,200,c=>haze(c,100,100,100,'#060a10ff','#0307179a','#06061e00'))
put('verge_counter_haze',170,170,c=>haze(c,85,85,85,'#111a52cc','#08123755','#05143e00'))
put('verge_sphere_l',26,26,c=>disc(c,13,13,12,lin(c,3,0,3,26,'#ffffff','#9cd5ff','#3648ba')))
put('verge_sphere_r',26,26,c=>disc(c,13,13,12,lin(c,13,0,13,26,'#7376d7','#aca8ea','#2d307f')))
put('verge_bead',38,38,c=>{haze(c,19,19,18,'#ffffffdd','#c5ddff4a','#6d87fa00');disc(c,19,19,3.4,'#fff')})
put('verge_flash',96,96,c=>{haze(c,48,48,47,'#e0fffffa','#86abff72','#364aff00');disc(c,48,48,4,'#fff')})
const f=(n)=>String(n).padStart(2,'0')
for(let n=0;n<60;n++){
 put('verge_pair_'+n,64,40,c=>lettering(c,f(n),32,20,30,'#ffffff',{scale:1.06,track:14}))
 if(n<31)put('verge_day_'+(n+1),42,22,c=>lettering(c,f(n+1),21,11,14,'#ffffff',{track:95,face:'strong'}))
 if(n<7)put('verge_week_'+(n+1),54,22,c=>lettering(c,['SUN','MON','TUE','WED','THU','FRI','SAT'][n],27,11,14,'#ffffff',{track:95,face:'strong'}))
 put('verge_count_'+(n+1),64,28,c=>lettering(c,f(n+1)+'s',32,14,17,'#ffffff',{track:35,face:'strong'}))
}
put('verge_colon',16,40,c=>lettering(c,':',8,20,30,'#ffffff',{scale:1.06,track:14}))
const slots=[[240,117,1],[240,342,1],[122,240,.73],[358,240,.73]]
const slotRows=Array.from({length:720},(_,m)=>arrange(m*60))
fs.writeFileSync(path.join(out,'slots.json'),JSON.stringify(slotRows))
const clamp=x=>Math.min(1,Math.max(0,x)), ramp=(s,a,b)=>{let x=clamp((s-a)/(b-a));return x*x*(3-2*x)}
function tint(name,col){let b=C(tiles[name].width,tiles[name].height),c=b.getContext('2d');c.drawImage(tiles[name],0,0);c.globalCompositeOperation='source-in';c.fillStyle=col;c.fillRect(0,0,b.width,b.height);return b}
function render(time,aod,filename,weekday=3,date=29){
 if(aod)time=60*Math.floor(time/60)
 let s=sweep(time);s.time=time
 const im=C(480,480),c=im.getContext('2d')
 const img=(n,x,y,w=tiles[n].width,h=tiles[n].height,col)=>c.drawImage(col?tint(n,col):tiles[n],x,y,w,h)
 const rot=(ang,fn)=>{c.save();c.translate(240,240);c.rotate(ang*Math.PI/30);c.translate(-240,-240);fn();c.restore()}
 c.beginPath();c.arc(240,240,240,0,2*Math.PI);c.clip();c.fillStyle='#000';c.fillRect(0,0,480,480)
 if(aod)img('verge_ambient_ring',0,0)
 else{
 let idx=s.sec<2?Math.floor(s.sec*4):Math.floor(s.sec)+6
 rot(s.base,()=>img('verge_field_'+idx,0,0,480,480))
 c.globalAlpha=ramp(s.sec,.85,1.17)
 for(const ang of [s.left,s.right])rot(ang,()=>img('verge_bead',221,10))
 c.globalAlpha=1-ramp(s.sec,.98,1.24)
 rot(s.base,()=>img('verge_flash',192,29+422*ramp(s.sec,.04,1.06)-48))
 c.globalAlpha=1
 }
 const now=arrange(time),prev=arrange(time-60)
 function renderAt(kind,i,alpha){
 if(alpha<=0)return
 const [x,y,z]=slots[i]
 c.save();c.globalAlpha=alpha;c.translate(x,y);c.scale(z,z);c.translate(-240,kind===0?(aod?-106:-117):-342)
 if(kind===0){
 if(!aod)img('verge_label_haze',140,12)
 const hh=Math.floor(time/3600)%24, mm=s.base,col=aod?'#a3b0c9':'#f7fbff'
 img('verge_pair_'+hh,177,86,64,40,col);img('verge_colon',232,86,16,40,col);img('verge_pair_'+mm,239,86,64,40,col)
 if(!aod){img('verge_week_'+weekday,192,131,54,22,'#acccff');img('verge_day_'+date,246,131,42,22,'#acccff')}
 }else{
 let delta=24*(60-s.sec)/60
 img('verge_counter_haze',155,250)
 img('verge_sphere_l',227-delta,312);img('verge_sphere_r',227+delta,312)
 img('verge_count_'+(60-Math.floor(s.sec)),208,345,64,28,'#d8e9ff')
 }
 c.restore()
 }
 for(let k=0;k<(aod?1:2);k++)if(aod||now[k]===prev[k])renderAt(k,now[k],1);else{let f=ramp(s.sec,0,.35);renderAt(k,s.sec<.175?prev[k]:now[k],Math.abs(2*f-1))}
 if(!aod)img('verge_hub_haze',170,170)
 rot(aod?s.base:s.minute,()=>img(aod?'verge_aod_minute':'verge_minute',216,5))
 rot(s.hour,()=>img(aod?'verge_aod_hour':'verge_hour',216,5))
 img(aod?'verge_hub_aod':'verge_hub',226,226)
 fs.writeFileSync(path.join(P,filename+'.png'),im.toBuffer('image/png'))
}
render(10*3600+8*60+31.6,false,'active')
render(10*3600+8*60,true,'ambient')
render(10*3600+8*60+59.95,false,'meeting')
render(39887,false,'picker',1,13);fs.copyFileSync(path.join(P,'picker.png'),path.join(D,'preview.png'))
