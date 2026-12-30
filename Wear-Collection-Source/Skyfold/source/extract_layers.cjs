// Extract deterministic watch assets directly from the approved concept renderer.
// Original source is unmodified. Only its private drawing helpers are exposed here.
const fs=require('node:fs'), path=require('node:path'), Module=require('node:module')
const C=path.join(__dirname,'concept','Skyfold.cjs')
const m=new Module(C,module);m.filename=C;m.paths=Module._nodeModulePaths(path.dirname(C))
m._compile(fs.readFileSync(C,'utf8')+`
module.exports.layers={sky,scene,fog,sun,disc,rad,box,line,vert,tile,card,digits,ambientScene,ridge,rand,lettering,info,weather,setCloud,
 ambientBackground(c,k){const l=lettering,i=info;lettering=()=>{};info=()=>{};try{ambientScene(c,'MON 28 DEC',k,'CURRENT',[10,8])}finally{lettering=l;info=i}},
 neutral(c){sky(c,1)}, moon(c){disc(c,238,282,76,rad(c,238,282,76,[[0,'#d9f2ffab'],[1,'#c0ebff00']]));disc(c,238,281,38,rad(c,230,266,57,[[0,'#ffffff'],[1,'#91aacb']]));for(let i=0;i<75;i++){const a=i*5,r=Math.sqrt(rand(i))*31;disc(c,238+r*sin(a),281+r*cos(a),.35+rand(i+6)*5,'#5c749912')}},
 ambientNeutral(c){c.lineWidth=1.7;c.strokeStyle='#3a5871';c.beginPath();for(let i=20;i<=460;i+=2)c.lineTo(i,297+(ridge(i,2)-298)*.74);c.stroke();box(c,183,253,114,74,24,'black');}
};`,C)
const {createCanvas,loadImage}=require(path.join(path.dirname(C),'node_modules','@napi-rs/canvas'))
const L=m.exports.layers
const root=path.resolve(process.argv[2]),D=path.join(root,'res/drawable-nodpi')
fs.mkdirSync(D,{recursive:true});fs.mkdirSync(path.join(root,'previews'),{recursive:true})
const png=(name,c)=>fs.writeFileSync(path.join(D,name+'.png'),c.toBuffer('image/png'))
function draw(w,h,fn){const b=createCanvas(w,h),c=b.getContext('2d');fn(c);return b}
function stack(c){c.shadowColor='#001020ba';c.shadowBlur=14;c.shadowOffsetY=6;L.box(c,-92,-80,184,166,14,'#182433');c.shadowColor='transparent';c.shadowBlur=0;c.shadowOffsetY=0;for(let j=2;j>0;j--){L.box(c,-90,-80+j*2.8,180,160,14,'#f1f3f4');L.box(c,-90,-80+j*2.8,180,160,14,'#77818a',1)}}
function hinge(c){L.line(c,-91,1.6,91,1.6,'#ffffffd6',1);L.line(c,-91,0,91,0,'#020b15d6',1.8);for(const sign of [-1,1]){L.box(c,sign*88-3,-8,6,16,2,'#0c141e');L.box(c,sign*88-2,-7,4,14,1,L.vert(c,-7,7,[[0,'#737a80'],[.45,'#e1e5e7'],[.6,'#9da4a9'],[1,'#555d60']]))}}
function ambientCard(c){L.box(c,-91,-80,182,160,14,'#314355',1.65);L.line(c,-91,0,91,0,'#2e4051',1);for(const side of [-1,1])L.box(c,side*89-2,-6,4,12,1,'#6b7c8f')}
async function main(){
 await m.exports.preload() // regenerated concept/cloud.png exactly
 png('card_stack',draw(240,216,c=>{c.translate(120,102);stack(c)}))
 png('card_hinge',draw(192,20,c=>{c.translate(96,10);hinge(c)}))
 png('ambient_card',draw(192,166,c=>{c.translate(96,83);ambientCard(c)}))
 // The 84-unit leaves contain the exact rounded corner, gradient and digit
 // kerning from the renderer. Separate upper/lower images let WFF physically
 // pivot each leaf without clipping any glyph or interpolating its value.
 png('shade_upper',draw(192,84,c=>{c.translate(96,84);L.box(c,-91,-80,182,160,14,'#000711')}))
 png('shade_lower',draw(192,84,c=>{c.translate(96,0);L.box(c,-91,-80,182,160,14,'#000711')}))
 for(let n=0;n<60;n++){
  const q=String(n).padStart(2,'0')
  png('upper_'+q,draw(192,84,c=>{c.translate(96,84);L.tile(c,n)}))
  png('lower_'+q,draw(192,84,c=>{c.translate(96,0);L.tile(c,n)}))
  png('ambient_'+q,draw(192,160,c=>{c.translate(96,80);L.digits(c,n,'#ffffff',true);c.clearRect(-96,-2,192,4)}))
 }
 for(let k=0;k<3;k++){
  png('sky_'+k,draw(480,480,c=>L.sky(c,k)))
  // Exact single ridge and original outlined symbol, isolated from clock/date.
  const full=draw(480,480,c=>L.ambientBackground(c,k))
  png('ambient_scene_'+k,draw(480,90,c=>c.drawImage(full,0,248,480,90,0,0,480,90)))
 }
 png('ambient_neutral',draw(480,90,c=>{c.translate(0,-248);L.ambientNeutral(c)}))
 png('sun',draw(176,176,c=>{c.translate(-134,-193);L.sun(c,222,281,44)}))
 png('moon',draw(152,152,c=>{c.translate(-162,-206);L.moon(c)}))
 // Six cloud sizes from the approved volume, with alpha baked exactly once.
 for(const [id,w,h,a] of [['day_small',95,46,.94],['day_large',159,79,1],['rain_a',152,82,.78],['rain_b',171,82,.95],['rain_c',136,56,.65],['night',136,53,.83]])
  png('cloud_'+id,draw(w,h,c=>L.fog(c,w/2,h/2,w,h,a)))
 // Original still rain shower for reduced-motion setting, same phase t=10.
 const clear=draw(480,480,c=>L.scene(c,1,10))
 // A separate rain-only layer taken from the original analytic function via code.
 png('rain_still',draw(480,140,c=>{c.translate(0,-235);for(let i=0;i<172;i++){const a=L.rand(i+87),x=L.rand(i+12)*515,y=(L.rand(i)*480+10*(94+a*150))%480;if(y<235||y>362)continue;const clamp=v=>Math.min(1,Math.max(0,v));const k=clamp((y-244)/40)*clamp((358-y)/27);L.line(c,x-y*.08,y,x-y*.08-2,y+8*a+5,'rgba(199,233,255,'+k*(a*.6)+')',.7+a*.6)}}))
 // Picker artwork is a source fixture; no installed device data is implied.
 // The original sample is retained visually except the non-existent city source.
 const oldTemp=L.weather[0].temp;L.weather[0].temp=13
 let prev;try{prev=draw(480,480,c=>m.exports.draw(c,480,{city:'CURRENT',time:56068,date:'WED 18 FEB'}))}finally{L.weather[0].temp=oldTemp}
 png('preview',prev)
 for(const [name,opts] of Object.entries({active:{},ambient:{ambient:1},rain:{kind:1},night:{kind:2,time:77110},forecast:{forecast:1},flip:{time:39600.32,motion:true},rain_ambient:{kind:1,ambient:1},night_ambient:{kind:2,time:77110,ambient:1}})){
  const b=draw(960,960,c=>m.exports.draw(c,960,{city:'CURRENT',...opts}));fs.writeFileSync(path.join(root,'previews',name+'.png'),b.toBuffer('image/png'))
 }
}
main().catch(e=>{console.error(e);process.exitCode=1})
