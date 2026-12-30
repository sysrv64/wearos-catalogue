// SPDX-License-Identifier: GPL-3.0-or-later
// Preserve original Overtone.cjs unmodified; export authorial drawing functions for compilation.
const fs = require('node:fs'), path = require('node:path');
const Module = require('node:module');
const {createCanvas,Path2D}=require('@napi-rs/canvas');
const concept=path.join(__dirname,'concept','Overtone.cjs');
const m=new Module(concept,module);m.filename=concept;m.paths=Module._nodeModulePaths(path.dirname(concept)).concat(module.paths);
m._compile(fs.readFileSync(concept,'utf8')+'\nmodule.exports={draw,waves,pointAt,palettes,glyph,caption};',concept);
const {draw,waves,pointAt,palettes,glyph,caption}=m.exports;
// Compile an additional source-derived renderer with just the bright central charge thread
// disabled. Native WFF draws that one exact moving curve in vector form above the diffuse
// atlas; all remaining glow/silk is verbatim original code.
const diffuse=new Module(concept,module);diffuse.filename=concept;diffuse.paths=m.paths;
const original=fs.readFileSync(concept,'utf8'),center='    stroke(4, 0, warm, 1.15, 0.71)';
if(original.split(center).length!==2)throw Error('Original warm core changed');
diffuse._compile(original.replace(center,'    // Native WFF handles this central thread.')+'\nmodule.exports={waves};',concept);
const diffuseWaves=diffuse.exports.waves;
const letters=require('./concept/letters.json').regular;
const phases=12, batteryBins=11, guard=24, side=528, pix=232;
const week=['SUN','MON','TUE','WED','THU','FRI','SAT'], month=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
const day=Array.from({length:31},(_,i)=>String(i+1));
const k=15/letters.H[1][3], track=105;
const advance=v=>[...v].reduce((sum,ch)=>sum+letters[ch][2]+track,0)*k;
const fmt=(a)=>String(a).padStart(2,'0');
const name=(theme,b,p)=>`wave_${theme}_${fmt(b)}_${fmt(p)}`;
function waveFrame(theme,battery,phase){
  // Supersample once, retaining a 24-unit guard on each side for exact charge-anchor compensation.
  const cv=createCanvas(pix*2,pix*2),c=cv.getContext('2d'),p=palettes[theme];
  c.scale(cv.width/side,cv.height/side);c.translate(guard,guard);
  const bg=c.createLinearGradient(0,0,100,480);[[0,p[0]],[.45,'#05030a'],[1,p[0]]].forEach(([a,b])=>bg.addColorStop(a,b));
  c.fillStyle=bg;c.fillRect(-guard,-guard,side,side);diffuseWaves(c,phase,battery,p,false,52);
  const out=createCanvas(pix,pix);let oc=out.getContext('2d');oc.imageSmoothingEnabled=true;oc.imageSmoothingQuality='high';oc.drawImage(cv,0,0,pix,pix);
  return out;
}
function digitFrame(theme,ambient,row,digit){
  const w=94,h=112,s=2,full=createCanvas(480*s,480*s),c=full.getContext('2d');
  c.scale(s,s); const p=palettes[theme],y=87+120*row;
  const g=c.createLinearGradient(0,78,0,329);
  for(const [u,co] of [[0,ambient?'#c7bdce':p[6]],[.5,ambient?'#c7bdce':'#ffffff'],[1,ambient?'#c7bdce':p[7]]])g.addColorStop(u,co);
  c.strokeStyle=g;c.lineWidth=ambient?5.05:7.05;c.lineJoin='round';c.lineCap='butt';
  c.translate(95,y);c.scale(1.06,1.01);if(digit===1)c.translate(6,0);c.stroke(glyph[digit]);
  const cv=createCanvas(w*s,h*s);cv.getContext('2d').drawImage(full,90*s,(y-5)*s,w*s,h*s,0,0,w*s,h*s);return cv;
}
function dateFrame(text){
  let width=Math.ceil(advance(text))+2,h=22,s=2,cv=createCanvas(width*s,h*s),c=cv.getContext('2d');
  c.scale(s,s);c.translate(0,18);c.scale(k,-k);c.fillStyle='#ffffff';
  for(const ch of text){const [d,box,adv]=letters[ch];if(d)c.fill(new Path2D(d));c.translate(adv+track,0);}return cv;
}
function activeGeometry(battery,phase){
  const result=[];let current=[];const grad=()=>({addColorStop(){}});
  const c={save(){},restore(){},translate(){},rotate(){},scale(){},fillRect(){},
    globalAlpha:1,createLinearGradient:grad,createRadialGradient:grad,
    beginPath(){current=[]},moveTo(...v){current.push(v)},bezierCurveTo(...v){current.push(v)},
    stroke(){if(this.lineWidth===1.15 && Math.abs(this.globalAlpha-.71)<1e-10)result.push(current)}};
  waves(c,phase,battery,palettes[0],false,52);if(result.length!==1)throw Error('Original core changed');
  return result[0];
}
function geometry(battery){
  const result=[];
  let current=[];
  const grad=()=>({addColorStop(){}});
  const c={save(){},restore(){},createLinearGradient:grad,createRadialGradient:grad,
    beginPath(){current=[]},moveTo(...v){current.push(v)},bezierCurveTo(...v){current.push(v)},
    stroke(){result.push({points:current,alpha:this.globalAlpha,width:this.lineWidth})}};
  waves(c,0,battery,palettes[0],1,52); return result;
}
function save(cv,out,file){fs.writeFileSync(path.join(out,file+'.png'),cv.toBuffer('image/png'));}
function generate(out){
  fs.mkdirSync(out,{recursive:true});
  // 132 finite source-rendered frames per theme. Exactly reproducible pinned canvas version.
  for(let theme=0;theme<3;theme++){
    for(let b=0;b<batteryBins;b++){
      for(let p=0;p<phases;p++)save(waveFrame(theme,b/(batteryBins-1),p*2*Math.PI/phases),out,name(theme,b,p));
    }
    console.log('wave palette',theme,'finished');
    for(let row=0;row<2;row++)for(let d=0;d<10;d++)save(digitFrame(theme,0,row,d),out,`digit_${theme}_${row}_${d}`);
  }
  for(let row=0;row<2;row++)for(let d=0;d<10;d++)save(digitFrame(0,1,row,d),out,`digit_aod_${row}_${d}`);
  for(const [type,arr] of Object.entries({weekday:week,day,month}))for(let i=0;i<arr.length;i++)save(dateFrame(arr[i]),out,`date_${type}_${i}`);
  const preview=createCanvas(480,480);draw(preview.getContext('2d'),480,{detail:52,time:56373,battery:0.82,date:'TUE 3 FEB'});save(preview,out,'preview');
  console.log('assets done');
}
const metadata=()=>({phases,batteryBins,guard,side,pix,space:advance(' '),track:track*k,palettes,
  tokens:Object.fromEntries(Object.entries({weekday:week,day,month}).map(([t,arr])=>[t,arr.map(v=>({text:v,advance:advance(v),width:Math.ceil(advance(v))+2}))])),
  geometry:[0,.5,1].map(geometry),geometrySamples:Array.from({length:101},(_,i)=>geometry(i/100))});
module.exports={draw,waves,pointAt,palettes,waveFrame,digitFrame,dateFrame,metadata,geometry,activeGeometry,name};
if(require.main===module){if(process.argv[2]==='--metadata')console.log(JSON.stringify(metadata()));else if(process.argv[2]==='--dates'){for(const [type,arr] of Object.entries({weekday:week,day,month}))for(let i=0;i<arr.length;i++)save(dateFrame(arr[i]),process.argv[3],`date_${type}_${i}`);}else generate(process.argv[2]);}
