// SPDX-License-Identifier: GPL-3.0-or-later
// Reproduce the supplied original paths exactly; no proprietary reference fonts or upstream artwork.
const fs=require('node:fs'),path=require('node:path'),Module=require('node:module');
const {createCanvas}=require('@napi-rs/canvas');
const file=path.join(__dirname,'studio.cjs');
const m=new Module(file,module);m.filename=file;m.paths=module.paths;
m._compile(fs.readFileSync(file,'utf8')+'\nmodule.exports.native={number,lettering,capstan};',file);
const {number,lettering}=m.exports.native;
const root=path.resolve(process.argv[2]),out=path.join(root,'res/drawable-nodpi');
fs.mkdirSync(out,{recursive:true});fs.mkdirSync(path.join(root,'previews'),{recursive:true});
function png(name,w,h,fn,scale=4){const cv=createCanvas(w*scale,h*scale),c=cv.getContext('2d');c.scale(scale,scale);fn(c);fs.writeFileSync(path.join(out,name+'.png'),cv.toBuffer('image/png'));}
for(const [id,h,w,sw,cw,ch] of [['hour',62,111,2.2,58,68],['minute',46,83,1.9,44,52]])for(const ambient of [false,true])for(let i=0;i<10;i++)png('cap_'+id+'_'+(ambient?'outline':'fill')+'_'+i,cw,ch,c=>number(c,String(i),cw/2,ch/2,h,w*90/185,'#ffffff',ambient?sw:0));
for(let d=1;d<=31;d++)png('cap_date_'+d,72,34,c=>lettering(c,String(d).padStart(2,'0'),36,17,27,'#ffffff',{face:'dot'}));
for(const [i,day] of ['SUN','MON','TUE','WED','THU','FRI','SAT'].entries())png('cap_week_'+(i+1),60,20,c=>lettering(c,day,30,10,14,'#ffffff',{face:'regular',track:45}));
for(const [id,right] of [['left',false],['right',true]])png('cap_tri_'+id,100,100,c=>{c.beginPath();c.moveTo(0,0);c.lineTo(100,0);c.lineTo(right?100:0,100);c.closePath();c.fillStyle='#ffffff';c.fill()},4);
for(const ambient of [0,1]){const cv=createCanvas(480,480);m.exports.draw(cv.getContext('2d'),480,{face:'Capstan',ambient,time:75946,weekday:'FRI',date:25});const b=cv.toBuffer('image/png');fs.writeFileSync(path.join(root,'previews',ambient?'ambient.png':'active.png'),b);if(!ambient)fs.writeFileSync(path.join(out,'preview.png'),b);}
