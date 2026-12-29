// Exact original SVG functions, exposed without modifying the supplied renderer.
const fs=require('node:fs'),path=require('node:path'),Module=require('module'),sharp=require('sharp');
const m=new Module(require.resolve('./Passage.cjs'),module);m.filename=require.resolve('./Passage.cjs');m.paths=module.paths;
m._compile(fs.readFileSync(m.filename,'utf8')+'\nmodule.exports={pair,label,home,rail,walker,palettes,path,circle,move,scale,left,right,half,mix};',m.filename);
const {pair,label,home,rail,walker,palettes,path:svgpath,circle,move,scale,left,right,half,mix}=m.exports;
const out=path.join(__dirname,'../res/drawable-nodpi'),tasks=[];
function png(name,s,w,h,factor=2){tasks.push(async()=>{const svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+(w*factor)+'" height="'+(h*factor)+'" viewBox="0 0 '+w+' '+h+'">'+s+'</svg>';await sharp(Buffer.from(svg)).png().toFile(path.join(out,name+'.png'));});}
for(let i=0;i<60;i++){const v=String(i).padStart(2,'0');for(const [prefix,ambient,factor] of [['pair',0,2],['night',1,1]])png(prefix+'_'+i,pair(v,v,114,72,'#FFFFFF',1,ambient),228,144,factor);}
for(let i=1;i<=45;i++)png('count_'+i,label(i+' min',40,15,20,'#FFFFFF',0,'medium',76),82,32,1);
png('now',label('Now',40,15,20,'#FFFFFF',0,'medium',76),82,32,1);
// Source rail masks: tint uses the palette at runtime; the curved route is the actual author path.
for(const [suffix,bar,factor] of [['a',6,2],['n',2.4,1]]){
 png('left_'+suffix,move(-75,-176,svgpath(left,'none','#FFFFFF',bar)),172,72,factor);
 png('right_'+suffix,move(-233,-233,svgpath(right,'none','#FFFFFF',bar)),174,72,factor);
 for(let i=0;i<=20;i++){
   const before=i/20,offset=(30+(half-70)*before)/half,dist=half*(1-offset);
   const s='<g stroke-dasharray="'+dist+' 500">'+svgpath(left,'none','#FFFFFF',bar)+'</g>';
   png('dash_'+suffix+'_'+i,move(-75,-176,s),172,72,1);
 }
}
const dark='#091106';
// Separable mask layers make both native ColorConfiguration palettes exact, with no color-ID comparison.
png('badge_disc',move(34,34,circle(0,0,32,'#FFFFFF')),68,68,2);
png('home_icon',move(34,34,home(dark)),68,68,2);
const railmask='<defs><mask id="m">'+move(34,34,rail('#FFFFFF','#000000'))+'</mask></defs><rect width="68" height="68" fill="'+dark+'" mask="url(#m)"/>';
png('train_icon',railmask,68,68,2);
png('walker_cut',move(32,32,circle(0,0,30,'black')),64,64,2);
png('walker_disc',move(32,32,circle(0,0,25,'#FFFFFF')),64,64,2);
for(let j=0;j<16;j++)png('gait_'+String(j).padStart(2,'0'),move(32,32,scale(.83,.83,walker(dark,2*Math.PI*j/16))),64,64,2);
png('cursor_cut',move(14,14,circle(0,0,13,'black')),28,28,2);
png('cursor_dot',move(14,14,circle(0,0,8.7,'#FFFFFF')),28,28,2);
png('node_disc',move(11,11,circle(0,0,9,'#FFFFFF')),22,22,2);
png('node_center',move(11,11,circle(0,0,4,'black')),22,22,2);
for(const [name,color] of [['l','#A9B697'],['m','#82958D']]){
 png('home_n_'+name,move(34,34,home(color)),68,68,1);
 png('train_n_'+name,move(34,34,rail(color,'black')),68,68,1);
}
png('walker_n',move(32,32,circle(0,0,30,'black')+scale(.83,.83,walker('#A9B697',0))),64,64,1);
png('node_n',move(11,11,circle(0,0,9,'#A9B697')+circle(0,0,4,'black')),22,22,1);
(async()=>{sharp.concurrency(1);for(let i=0;i<tasks.length;i+=10)await Promise.all(tasks.slice(i,i+10).map(f=>f()));})();
