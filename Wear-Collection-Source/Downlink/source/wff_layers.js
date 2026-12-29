// SPDX-License-Identifier: GPL-3.0-or-later
const fs=require('fs'),path=require('path'),cp=require('child_process');
const {render,label,box,dot,move,rotate,path:curve,line,ring,rad,sin,cos}=require('./core');
const {world,project}=require('./world');
// Derive isolated artwork from the exact original display source. Leave its renderer intact.
const Module=require('module'),m=new Module(require.resolve('./display'),module);m.filename=require.resolve('./display');m.paths=module.paths;
let code=fs.readFileSync(m.filename,'utf8').replace("start=10*3600+9*60+54)","start=10*3600+9*60+54,layer='all')");
code=code.replace(/ s\+=label\(pad\(hh\).*\n/,'');
code=code.replace(/ for\(let \[j,cy\][\s\S]*?\n \}\n if\(!night\)\{\n   let stamp=[\s\S]*?\n \}\n let center=/,'\n let center=');
code=code.replace(" s+=world(center,night)\n if(!night){"," if(layer !== 'top')s+=world(center,night)\n if(!night && layer!=='top'){");
m._compile(code+'\nmodule.exports={frame,stars,satellite,track};',m.filename);
const {frame}=m.exports;
const out=path.join(__dirname,'../res/drawable-nodpi'),temp=path.join(__dirname,'.phosphor-raster');
fs.mkdirSync(temp,{recursive:true});const exe=path.join(temp,'phosphor');
// Native canvas buffers are reclaimed at process exit, even when renderer
// allocations are outside the JavaScript heap. Enumerate frame geometry in
// the coordinator and rasterize bounded groups in fresh Node workers.
const workerStart=process.argv[2]==='--raster-batch'?Number(process.argv[3]):null;
const batchSize=12;
if(workerStart!==null&&(!Number.isInteger(workerStart)||workerStart<0))throw Error('Invalid raster batch');
if(workerStart===null)cp.execFileSync('g++',['-O2',path.join(__dirname,'phosphor.cpp'),'-o',exe]);
const crops=[];
let taskIndex=0;
function crt(name,s,n,night,rect,additive=false){
 const index=taskIndex++;
 const scale=n/480, [x,y,w,h]=rect.map(v=>Math.round(v*scale));
 if(workerStart===null){crops.push([name,w,h]);return;}
 if(index<workerStart||index>=workerStart+batchSize)return;
 // CPU renderer from original source, supersampled 2x. It computes CRT bloom and scanlines.
 const bg=additive?'<rect width="480" height="480" fill="black"/>':'';
 const px=render(bg+s,n*2).pixels;
 const data=cp.execFileSync(exe,[String(n),'480',night?'1':'0','0','2'],{input:px,maxBuffer:n*n*4+4096});
 const b=Buffer.alloc(w*h*4);
 for(let j=0;j<h;j++)data.copy(b,j*w*4,((y+j)*n+x)*4,((y+j)*n+x+w)*4);
 if(additive)for(let j=0;j<b.length;j+=4){const a=Math.max(b[j],b[j+1],b[j+2]); if(a){for(let c=0;c<3;c++)b[j+c]=Math.round(b[j+c]*255/a);}b[j+3]=a;}
 fs.writeFileSync(path.join(temp,name+'.rgba'),b);
}
const clip=s=>'<defs><clipPath id="face"><circle cx="240" cy="240" r="240"/></clipPath><linearGradient id="sea" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#073C2A"/><stop offset=".25" stop-color="#021810"/><stop offset="1" stop-color="#000403"/></linearGradient></defs><g clip-path="url(#face)">'+s+'</g>';
// The static starfield stays behind the moving upper sequence. Original AOD keeps the satellite and sparse stars, with no animation.
crt('sky',frame(2.25,false,'vt',10*3600+9*60+54,'top'),480,false,[0,0,480,480]);
crt('aod_art',frame(2.5,true,'vt',10*3600+9*60+54,'all'),960,true,[0,0,480,480]);
// 12-second original orbital sweep played both ways to avoid a jump. WFF may skip animation frames.
for(let i=0;i<96;i++){let t=i<=48?i/4:(96-i)/4;crt('orbit_'+String(i).padStart(3,'0'),frame(t,false,'vt',10*3600+9*60+54,'top'),480,false,[0,0,480,158]);}
for(let i=0;i<24;i++){
 let center=31+1.5*(2.25+6*Math.sin((i-2)*2*Math.PI/24)-6),[x,y]=project(rad(32-center),rad(31)),f=(i*.37+.18)%1;
 let art=world(center,false)+dot(x,y,10,'#001307')+ring(x,y,10,'#FFBB61',1.7)+dot(x,y,4.25,'#FFBB61')+ring(x,y,12+19*f,'#FFBB61',2);
 crt('globe_'+String(i).padStart(2,'0'),clip(art),960,false,[0,320,480,160]);
}
for(let i=0;i<10;i++){
 for(const [prefix,night,color] of [['digit',false,'#C9FFD2'],['night',true,'#6FA580']])crt(prefix+'_'+i,label(String(i),'vt',96,240,215,color,87,74),960,night,[188,151,104,128],true);
}
for(const [name,s] of [['prompt',label('>','vt',21,240,296,'#FFBB61')],['cursor',box(234,286,12,21,'#63FFA7')],['colon_active',box(231,185,18,18,'#FFDB94')+box(231,227,18,18,'#FFAC4E')],['colon_night',box(234,188,12,12,'#8AA083')+box(234,230,12,12,'#8AA083')]])crt(name,s,960,name==='colon_night',name.startsWith('colon')?[220,170,40,90]:[218,274,44,44],true);
const stamp=(s)=>label(s,'plex',18,240,296,'#63FFA7',18.5,0,.32);
for(const [prefix,values] of [['weekday',['SUN','MON','TUE','WED','THU','FRI','SAT']],['month',['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC']]])values.forEach((v,i)=>crt(prefix+'_'+i,stamp(v),960,false,[202,276,76,40],true));
for(let i=0;i<10;i++)crt('date_'+i,stamp(String(i)),960,false,[220,276,40,40],true);
if(workerStart===null){
 for(let start=0;start<taskIndex;start+=batchSize){
  cp.execFileSync(process.execPath,[__filename,'--raster-batch',String(start)],{stdio:'inherit'});
  console.log('CRT layers',Math.min(start+batchSize,taskIndex),'/',taskIndex);
 }
 fs.writeFileSync(path.join(temp,'index.json'),JSON.stringify(crops));
 cp.execFileSync('python3',[path.join(__dirname,'raster_png.py')]);
 fs.rmSync(temp,{recursive:true});
}
