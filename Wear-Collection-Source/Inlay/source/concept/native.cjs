// SPDX-License-Identifier: GPL-3.0-or-later
const {createCanvas,Path2D}=require('@napi-rs/canvas'), fs=require('fs'), path=require('path');
const {layout,draw,lettering,pairGlyphs,weekdays}=require('./studio.cjs'), letters=require('./letters.json');
const out=process.argv[2], dir=path.join(out,'res/drawable-nodpi'), prev=path.join(out,'previews');
fs.mkdirSync(dir,{recursive:true});fs.mkdirSync(prev,{recursive:true});
const N=200, PAD=20,S=160, pairs=new Set(), widths=new Set();
const table=Array.from({length:1440},(_,i)=>layout(i));
for(let i=0;i<1440;i++)for(let j=0;j<4;j++){let a=table[(i+1439)%1440].boxes[j],b=table[i].boxes[j];widths.add(b.d+'_'+b.w);if(a.d!==b.d)pairs.add(a.d+b.d);}
function save(key,w,h,fn){let cv=createCanvas(w,h);let c=cv.getContext('2d');fn(c);fs.writeFileSync(path.join(dir,key+'.png'),cv.toBuffer('image/png'))}
function glyph(c,d,w,mode){
 const [svg,[l,b,r,t]]=letters.main[d],p=new Path2D(svg);
 c.translate(N/2,N/2);c.scale(S/(r-l),-S/(t-b));c.translate(-(r+l)/2,-(t+b)/2);
 c.lineJoin='round';c.fillStyle='white';c.strokeStyle='white';
 if(mode==='fill')c.fill(p);
 else if(mode==='halo'){c.lineWidth=18*(r-l)/w;c.stroke(p);c.fill(p);}
 else {c.lineWidth=6.7*(r-l)/w;c.stroke(p);c.globalCompositeOperation='destination-out';c.fill(p);}
}
for(let d=0;d<10;d++)save('inlay_fill_'+d,N,N,c=>glyph(c,String(d),160,'fill'));
for(const key of widths){const [d,w]=key.split('_');const k=key.replace('.','p');save('inlay_halo_'+k,N,N,c=>glyph(c,d,+w,'halo'));save('inlay_aod_'+k,N,N,c=>glyph(c,d,+w,'aod'));}
const steps=12;
for(const pair of pairs)for(let i=1;i<steps;i++){
 const contours=pairGlyphs(...pair),v=i/steps;
 for(const type of ['fill','halo'])save('inlay_m_'+pair+'_'+i+'_'+type,N,N,c=>{
   c.translate(N/2,N/2);c.beginPath();
   for(const loop of contours){loop.forEach(([a,b],j)=>{const x=(a.x+(b.x-a.x)*v)*S,y=(a.y+(b.y-a.y)*v)*S;j?c.lineTo(x,y):c.moveTo(x,y)});c.closePath()}
   c.fillStyle='white';c.strokeStyle='white';c.lineJoin='round';c.lineWidth=18;
   if(type==='halo')c.stroke();c.fill('evenodd');
 });
}
for(const kind of ['fill','outline','halo'])save('inlay_badge_'+kind,124,124,c=>{
 c.translate(62,62);c.beginPath();for(let i=0;i<300;i++){const a=i*2*Math.PI/300,r=50*(1+.063*Math.cos(a*10));c.lineTo(r*Math.cos(a),r*Math.sin(a))}c.closePath();c.lineJoin='round';c.fillStyle='white';c.strokeStyle='white';
 if(kind==='halo'){c.lineWidth=13;c.stroke();c.fill()}else if(kind==='outline'){c.lineWidth=2.65;c.stroke()}else c.fill();
});
for(let day=1;day<=31;day++)for(let long=0;long<2;long++)save('inlay_day_'+day+'_'+long,100,60,c=>lettering(c,String(day),50,30,50*(.78-.1*long),'white',{track:-24,width:50*1.33}));
for(let d=0;d<7;d++)save('inlay_week_'+d,100,25,c=>lettering(c,weekdays[d],50,12.5,50*.318,'white',{track:22,width:55}));
for(const [name,m,ambient] of [['active',609,false],['ambient',609,true],['center',671,false],['six',676,false]]){let cv=createCanvas(480,480);draw(cv.getContext('2d'),480,{time:m*60+55,ambient,still:true,date:new Date(2026,11,29)});fs.writeFileSync(path.join(prev,name+'.png'),cv.toBuffer('image/png'))}
const picker=createCanvas(480,480);draw(picker.getContext('2d'),480,{time:56288,ambient:false,still:true,date:new Date(2026,11,25)});fs.writeFileSync(path.join(dir,'preview.png'),picker.toBuffer('image/png'));
fs.writeFileSync(path.join(out,'layout.json'),JSON.stringify({table,widths:[...widths].sort(),pairs:[...pairs].sort(),steps}));
console.log('Inlay source: 1440 layout states,',widths.size,'stroke masters,',pairs.size,'morph pairs');
