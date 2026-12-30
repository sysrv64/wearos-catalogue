// SPDX-License-Identifier: GPL-3.0-or-later
const fs=require('node:fs'),path=require('node:path'),Module=require('node:module');
const {createCanvas}=require('@napi-rs/canvas');
const file=path.join(__dirname,'studio.cjs');
const m=new Module(file,module);m.filename=file;m.paths=module.paths;
const original=fs.readFileSync(file,'utf8').replace("__dirname + '/motion.bin'","process.argv[3]");
m._compile(original+'\nmodule.exports.native={number,lettering,jaw};',file);
const {number,lettering,jaw}=m.exports.native,root=path.resolve(process.argv[2]),out=path.join(root,'res/drawable-nodpi');
fs.mkdirSync(out,{recursive:true});fs.mkdirSync(path.join(root,'previews'),{recursive:true});
function png(name,w,h,fn,scale=2){const cv=createCanvas(w*scale,h*scale),c=cv.getContext('2d');c.scale(scale,scale);fn(c);fs.writeFileSync(path.join(out,name+'.png'),cv.toBuffer('image/png'));}
for(const [side,id] of [[-1,'left'],[1,'right']])for(const a of [0,1])png('hopper_jaw_'+id+'_'+a,240,250,c=>{c.translate(side<0?240:0,125);jaw(c,side,'#ffffff',a)});
for(const a of [0,1])for(let i=0;i<10;i++)png('hopper_num_'+a+'_'+i,80,90,c=>number(c,String(i),40,45,82,149*90/188,'#ffffff',a?2.4:0),4)
for(const [i,d] of ['SUN','MON','TUE','WED','THU','FRI','SAT'].entries())png('hopper_day_'+(i+1),100,26,c=>lettering(c,d,50,13,19,'#ffffff',{face:'dot',track:42}),3);
for(let i=1;i<=31;i++)png('hopper_date_'+i,100,26,c=>lettering(c,String(i).padStart(2,'0'),50,13,19,'#ffffff',{face:'dot',track:42}),3);
for(const a of [0,1]){const cv=createCanvas(480,480);m.exports.draw(cv.getContext('2d'),480,{ambient:a,time:32266,weekday:'TUE',date:21});const b=cv.toBuffer('image/png');fs.writeFileSync(path.join(root,'previews',a?'ambient.png':'active.png'),b);if(!a)fs.writeFileSync(path.join(out,'preview.png'),b)}
