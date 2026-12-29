const fs=require('fs'),path=require('path'),{render,move,rotate,dot,line,path:p}=require('./core'),{text,bell}=require('./face');const out=path.join(__dirname,'../res/drawable-nodpi');
function png(name,s,w,h,scale=2){fs.writeFileSync(path.join(out,name+'.png'),render(s,w*scale,w,h).asPng())}
for(let i=0;i<60;i++)for(const [prefix,color,stroke,scale] of [['pair','#191815',14,2],['pair_night','#D5D1C2',9,1]]){
 const s=text(String(i).padStart(2,'0'),'bodoni-moda4',72,60,99,130,color,.085).replaceAll('stroke="none" stroke-width="0"','stroke="'+color+'" stroke-width="'+stroke+'"');
 png(prefix+'_'+i,s,144,120,scale);
}
for(const [prefix,color,scale] of [['date','#191815',2],['date_night','#9B968D',1]]){
 ['SUN','MON','TUE','WED','THU','FRI','SAT'].forEach((s,i)=>png(prefix+'_week_'+i,text(s,'inter7',30,18,15,54,color,.168),60,36,scale));
 for(let i=1;i<=31;i++)png(prefix+'_day_'+i,text(String(i),'inter7',18,18,15,29,color,.082),36,36,scale);
}
for(const [prefix,color,scale] of [['left','#191815',2],['left_night','#A8A29A',1]]){
 for(let i=0;i<60;i++)png(prefix+'_'+i,text(i+' MIN','inter7',50,18,17,89,color,.124),100,36,scale);
}
png('bell_active',bell(16,16,'#DB3912'),32,32,2);png('bell_night',bell(16,16,'#F65932'),32,32,1);
png('marker_active',p('M240 53l-7.4 17h14.8Z','#191815'),480,480,2);
png('marker_night',p('M240 53l-7.4 17h14.8Z','#F7F2E7'),480,480,1);
png('deadline_marker',line(240,58,240,71,'#DB3912',3.2),480,480,1);
// Original ambient crease outline, including its dark bevel side.
for(let i=0;i<60;i++){const tick=p('M240 15 L240 49','none','#F65932',i%5===0?3.1:1.8),side=p('M240 15 L236 52 L240 49 Z','#772B19');png('tick_full_'+i,rotate((i+.5)*6,240,240,side+tick),480,480,1)}
