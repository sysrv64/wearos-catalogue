// SPDX-License-Identifier: GPL-3.0-or-later
const {transmission,belt}=require('./studio.cjs');
const seen=new Set(),fixtures=[];
for(let sec=0;sec<43200;sec+=1){const h=Math.floor(sec/3600),m=(sec%3600)/60,w=transmission(h,m).wheels,r=belt(w);const route=r.route.map(e=>w.indexOf(e.a)+''+w.indexOf(e.b)).join(',');
if(!seen.has(route)){seen.add(route);fixtures.push(sec);}}
fixtures.push(10*3600+9*60+38,6*3600,12*3600,23*3600+59*60+59,10*3600+9*60+38.5);
const out=[];
for(const s of fixtures)for(const ambient of [false,true]){
 const h=Math.floor(s/3600),m=Math.floor(s/60)%60,sec=s%60;
 const wheels=transmission(h,m+(ambient?0:sec/60)).wheels;const b=belt(wheels);
 const topology=b.route.map(e=>wheels.indexOf(e.a)+''+wheels.indexOf(e.b)).join(',');
 const [x,y,p]=b.at(sec/60);
 out.push({s,ambient,h,m,wheels,topology,total:b.total,bead:[x-10*Math.cos(p),y-10*Math.sin(p)]});
}
console.log(JSON.stringify(out));
