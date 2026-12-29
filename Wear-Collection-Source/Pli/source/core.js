const {Resvg}=require('@resvg/resvg-js'),fs=require('fs')

const run=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('')
const rad=x=>x*Math.PI/180
const {sin,cos,round,abs,PI,min,max,atan2,sqrt,floor}=Math
const clamp=x=>min(1,max(0,x)),smooth=t=>clamp(t)**2*(3-2*clamp(t))
const dot=(x,y,r,c)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>'
const box=(x,y,w,h,c)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+c+'"/>'
const path=(d,c,stroke='none',w=1,extra='')=>'<path d="'+d+'" fill="'+c+'" stroke="'+stroke+'" stroke-width="'+w+'" '+extra+'/>'
const line=(x,y,u,v,c,w=1,ext)=>path('M'+x+','+y+'L'+u+','+v,'none',c,w,ext)
const ring=(x,y,r,c,w=1,extra='')=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="none" stroke="'+c+'" stroke-width="'+w+'" '+extra+'/>'
const group=(t,s,pr='')=>'<g transform="'+t+'" '+pr+'>'+s+'</g>'
const move=(x,y,s)=>group('translate('+x+' '+y+')',s)
const rotate=(a,x,y,s)=>group('rotate('+a+' '+x+' '+y+')',s)
const opacity=(a,s)=>'<g opacity="'+clamp(a)+'">'+s+'</g>'
const mix=(a,b,t)=>'#'+[1,3,5].map(j=>round(parseInt(a.slice(j,j+2),16)*(1-clamp(t))+parseInt(b.slice(j,j+2),16)*clamp(t)).toString(16).padStart(2,'0')).join('')
const tint=(c,t)=>mix('#000000',c,t)
const pad=n=>String(n).padStart(2,'0')
function render(src,size=480,w=480,h=480){return new Resvg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+h+'" width="'+w+'" height="'+h+'">'+src+'</svg>',{fitTo:{mode:'width',value:size}}).render()}
module.exports={run,rad,sin,cos,round,abs,PI,min,max,atan2,sqrt,floor,clamp,smooth,dot,box,path,line,ring,group,move,rotate,opacity,mix,tint,pad,render,fs}
