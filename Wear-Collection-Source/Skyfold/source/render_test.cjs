// Host compositor of the extracted WFF layers, not an Android renderer.
// It independently composes the emitted image resources at the WFF geometry
// and compares them to the original source renderer on matching fixtures.
const fs=require('node:fs'),path=require('node:path'),Module=require('node:module')
const root=path.resolve(process.argv[2]||path.join(__dirname,'..')),C=path.join(root,'source/concept/Skyfold.cjs')
const m=new Module(C,module);m.filename=C;m.paths=Module._nodeModulePaths(path.dirname(C))
m._compile(fs.readFileSync(C,'utf8')+'\nmodule.exports.test={lettering,info};',C)
const {createCanvas,loadImage}=require(path.join(path.dirname(C),'node_modules','@napi-rs/canvas'))
const images={}
const out=path.join(root,'previews')
function cv(){const b=createCanvas(480,480),c=b.getContext('2d');c.beginPath();c.arc(240,240,240,0,Math.PI*2);c.clip();c.fillStyle='#000';c.fillRect(0,0,480,480);return [b,c]}
function two(n){return String(n).padStart(2,'0')}
function ramp(s,a,b){let t=Math.max(0,Math.min(1,(s-a)/(b-a)));return t*t*(3-2*t)}
function draw(c,id,x,y,w,h){const a=images[id];if(!a)throw Error(id);c.drawImage(a,x,y,w??a.width,h??a.height)}
function half(c,n,upper,x,scale=1,dim=0){
 if(scale<.002)return
 c.save();c.translate(x,182);c.scale(1+.036*(1-scale),scale)
 const y=upper?-84:0
 draw(c,(upper?'upper_':'lower_')+two(n),-96,y)
 if(dim>0){c.globalAlpha=dim;draw(c,upper?'shade_upper':'shade_lower',-96,y)}
 c.restore()
}
function card(c,x,now,old,s,delay,motion){
 draw(c,'card_stack',x-120,80)
 const f=motion?ramp(s,delay,delay+.64):1
 if(f>=1||now===old){half(c,now,true,x);half(c,now,false,x)}
 else{const z=Math.cos(f*Math.PI);half(c,now,true,x,1,.35*Math.max(0,z));half(c,old,false,x,1,.5*(1-Math.abs(z)));if(z>0)half(c,old,true,x,z,.21*(1-z));else half(c,now,false,x,-z,.32*(1+z))}
 draw(c,'card_hinge',x-96,172)
}
function cloud(c,id,x,y,shift,d){const a=images['cloud_'+id];draw(c,'cloud_'+id,Math.round(x-a.width/2+shift*d),Math.round(y-a.height/2))}
function active(c,k,t,motion,label){
 draw(c,'sky_'+k,0,0)
 m.exports.test.lettering(c,'MON 28 DEC',240,65,17,'#f0f7ff',{track:188})
 const now=m.exports.timeParts(t),old=m.exports.timeParts(t-1)
 for(let i=0;i<2;i++)card(c,i?338:142,now[i],old[i],t%60,i?0:.085,motion)
 const d=Math.sin((motion?t:10)*Math.PI/8)*5
 if(k===0){draw(c,'sun',134,193);cloud(c,'day_small',179,304,.4,d);cloud(c,'day_large',268,302,1,d)}
 else if(k===1){cloud(c,'rain_a',211,291,-1,d);cloud(c,'rain_b',259,279,1,d);cloud(c,'rain_c',237,300,-1,d);draw(c,'rain_still',0,235)}
 else{draw(c,'moon',162,206);cloud(c,'night',268,312,1,d)}
 m.exports.test.info(c,k,label,false)
}
function ambient(c,k,t,label){
 const now=m.exports.timeParts(t)
 m.exports.test.lettering(c,'MON 28 DEC',240,65,17,'#889cb0',{track:188})
 for(let i=0;i<2;i++){let x=i?338:142;draw(c,'ambient_card',x-96,99)
 const a=images['ambient_'+two(now[i])],tile=createCanvas(192,160),q=tile.getContext('2d');q.drawImage(a,0,0);q.globalCompositeOperation='source-in';q.fillStyle='#bbccd9';q.fillRect(0,0,192,160);c.drawImage(tile,x-96,102)}
 draw(c,'ambient_scene_'+k,0,248)
 m.exports.test.info(c,k,label,true)
}
async function main(){
 await m.exports.preload()
 for(const f of fs.readdirSync(path.join(root,'res/drawable-nodpi')).filter(f=>f.endsWith('.png')))images[f.slice(0,-4)]=await loadImage(path.join(root,'res/drawable-nodpi',f))
 const stats=[]
 for(const [name,k,t,aod,motion,forecast] of [['day',0,36490,false,false,false],['rain',1,36490,false,false,false],['night',2,77110,false,false,false],['forecast',1,36490,false,false,true],['day_aod',0,36490,true,false,false],['rain_aod',1,36490,true,false,false],['night_aod',2,77110,true,false,false],['flip_early',0,39600.18,false,true,false],['flip_late',0,39600.46,false,true,false]]){
  const [b,c]=cv(),[o,oc]=cv()
  const label=forecast?'IN 3 HRS':'CURRENT'
  if(aod)ambient(c,k,t,label);else active(c,k,t,motion,label)
  m.exports.draw(oc,480,{time:t,kind:k,upcoming:k,ambient:+aod,forecast:+forecast,motion,city:'CURRENT'})
  const x=b.data(),y=o.data();let delta=0,count=0
  for(let i=0;i<x.length;i+=4){if(x[i+3]===0&&y[i+3]===0)continue;for(let j=0;j<3;j++)delta+=Math.abs(x[i+j]-y[i+j]);count+=3}
  const mean=delta/count
  if(mean>3.0)throw Error(name+' excessive mean pixel difference '+mean)
  stats.push({name,meanRgbL1:mean})
  fs.writeFileSync(path.join(out,'native_'+name+'.png'),b.toBuffer('image/png'))
 }
 console.log(JSON.stringify(stats,null,2));console.log('PASS original source/bitmap-layer composition at nine states. Host text geometry uses source lettering; Android font rendering is not simulated.')
}
main().catch(e=>{console.error(e);process.exitCode=1})
