const {seq,move,group,turn,rect,dot,path,type,arc}=require('./shapes')
const {Resvg}=require('@resvg/resvg-js'),fs=require('fs')
const run=(n,f)=>seq(n).map(f).join('')
const stroke=(d,c,w)=>path(d,'none','stroke="'+c+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round"')
const fmt=n=>String(n).padStart(2,'0')
const render=(src,file,size=600,w=480,h=480)=>fs.writeFileSync(file+'.png',new Resvg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+h+'" width="'+w+'" height="'+h+'">'+src+'</svg>',{fitTo:{mode:'width',value:size}}).render().asPng())
const black=dot(240,240,240,'#000')
const mix=(a,b,f)=>'#'+[1,3,5].map(k=>Math.round(parseInt(a.slice(k,k+2),16)*(1-f)+parseInt(b.slice(k,k+2),16)*f).toString(16).padStart(2,'0')).join('')
const tint=(c,f)=>mix('#000000',c,f)
const format=(s,size,max,x,y,c,sty='soft',spacing=.07)=>{
 const f=require('./outlines.json')[sty]
 const width=[...s].reduce((a,ch)=>a+f[ch][1][2]-f[ch][1][0],0)*size/1432+size*(spacing*(s.length-1)+.023*(s.slice(0,1)==='1'||s.slice(-1)==='1'))
 return move(x,y,group('scale('+Math.min(1,max/width)+' 1)',type(s,sty,size,0,0,c,spacing)))
}
const line=(x,y,u,v,c,w)=>stroke('M'+x+' '+y+' L'+u+' '+v,c,w)
const circ=(x,y,r,c,w)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="none" stroke="'+c+'" stroke-width="'+w+'"/>'
function date(x,y,a,b){
 return type('SUN','tiny',16,x,y-17,a,.09)+type('27','lower',28,x,y+13,b,.065)
}
function pulse(x,y,a,b){
 return move(x,y+17,group('scale(.79)',path('M0 13C-31 -8 -9 -23 0 -11 C9 -23 31 -8 0 13Z',a)))+type('72','lower',24,x,y-13,b,.056)
}
const colors=[
 ['#CDFB85','#65E9D1','#FDFEE1','#B0FBED','#FFAB98','#243819','#072B2A'],
 ['#B9F8E6','#9FABFF','#F3FFFA','#DBDEFF','#FFCB93','#143831','#1E2148'],
 ['#FFBC91','#FD94BA','#FFEEE3','#FFD9F0','#E4F49B','#3B2119','#38152C'],
 ['#D3B9FF','#FFAAC4','#F5EBFF','#FFDEEC','#BEEDDF','#311F4E','#411D32']
]
const rad=t=>t*Math.PI/180
const gradient=(id,arr)=>'<defs><linearGradient id="'+id+'" x1="0" x2="1" y1=".15" y2=".85">'+arr.map((c,j)=>'<stop offset="'+(j/(arr.length-1))+'" stop-color="'+c+'"/>').join('')+'</linearGradient></defs>'
const capsule=(x,y,a,w,h,c)=>move(x,y,turn(a,0,0,rect(-w/2,-h/2,w,h,h/2,c)))
const idcount=[0]
function edge(n,w=0){
 const a=220+w,b=116+w,d=104,t=70+w,r=n+w
 const u=34+(1-(n-21)/66)*12
 return 'M'+(-a)+' 0 C'+[-a,-t,-d-55,-b,-d,-b]+' C'+[-d+74,-b,-u,-r,0,-r]+' C'+[u,-r,d-74,-b,d,-b]+' C'+[d+55,-b,a,-t,a,0]+' C'+[a,t,d+55,b,d,b]+' C'+[d-74,b,u,r,0,r]+' C'+[-u,r,-d+74,b,-d,b]+' C'+[-d-55,b,-a,t,-a,0]+'Z'
}
function contour(n,size=0){
 let f=edge(n,size), legs=f.slice(1,-1).split(' C').map(z=>z.split(/[ ,]/).map(Number))
 let last=legs.shift(), points=[[...last,0]],len=0
 for(let [x1,y1,x2,y2,x3,y3] of legs){
   for(let i=1;i<=120;i++){
    let t=i/120,w=1-t,pt=[last[0]*w*w*w+3*x1*w*w*t+3*x2*w*t*t+x3*t*t*t,last[1]*w*w*w+3*y1*w*w*t+3*y2*w*t*t+y3*t*t*t]
    let [x,y]=points.at(-1)
    len+=Math.hypot(x-pt[0],y-pt[1])
    points.push([...pt,len])
   }
   last=[x3,y3]
 }
 function get(t,offset=0){
  let v=((t+5)%1)*len
  let k=Math.max(1,points.findIndex(p=>p[2]>=v))
  let [x,y,e]=points[k-1],[a,b,s]=points[k],r=(v-e)/(s-e)
  return [x+(a-x)*r+offset*(b-y)/(s-e),y+(b-y)*r-offset*(a-x)/(s-e)]
 }
 function seg(from,to,offset=0){
   let count=Math.max(2,Math.ceil(600*(to-from)))
   return 'M'+seq(count+1).map(i=>get(from+i*(to-from)/count,offset)).join(' L')
 }
 return {get,len,seg,d:f}
}
const rot=44
function mitosis(h=10,m=9,s=42,night=false){
 const stamp='b'+h+'m'+m+'s'+(night?'night':s)
 const [a,b,ice,bt,hot,d1,d2]=colors[0]
 const p=(x,y)=>[240+x*Math.cos(rad(rot))-y*Math.sin(rad(rot)),240+x*Math.sin(rad(rot))+y*Math.cos(rad(rot))]
 const at=f=>move(240,240,turn(rot,0,0,f))
 let body=black
 const neck=16+75*(1-s/60)
 if(!night){
 const {get,d}=contour(neck,-3)
 body+=gradient(stamp,[a,b])+gradient('d'+stamp,[tint(d1,.77),tint(d2,.83)])
 body+=at(path(d,'url(#d'+stamp+')')+stroke(d,'url(#'+stamp+')',3.55))
 for(let i=1;i<60;i++){
   if(i===30)continue
   const t=0.25+i/60
   const main=i>30?a:b
   const c=i<s?main:mix(i>30?d1:d2,main,.42)
   if(i===s)body+=at(dot(...get(t,11.6),6.2,hot))
   else body+=at(line(...get(t,8.5),...get(t,i%5===0?16:12.1),c,4.28))
 }
 body+=move(373,120,group('scale(1.11)',date(0,0,b,ice)))+move(107,361,group('scale(1.1)',pulse(0,0,hot,ice)))
 for(let t of [.25,.75])body+=at(dot(...get(t),11,'#000')+dot(...get(t),7.15,hot))
 }else{
   const cell='M-217 0 C-217 -66 -165 -113 -104 -113 C-32 -113 -10 -58 -10 0 C-10 58 -32 113 -104 113 C-165 113 -217 66 -217 0Z'
   body+=at(stroke(cell,'#69805B',2.65)+turn(180,0,0,stroke(cell,'#53807A',2.65)))
   for(let k of [-1,1])body+=at(dot(0,k*25,4.6,'#BA8D79'))
 }
 for(let j=0;j<2;j++){
   const c=j?b:a,d=j?d2:d1
   const fill=night?j?'#548E82':'#7F995A':mix(d,c,.58)
   const mute=mix(d,c,.29)
   const x=j?105:-105
   const color=night?j?'#9ABFBB':'#BAC9A8':j?bt:ice
   const X=move(-8,72,turn(-27,0,0,group('scale(.76)',stroke('M-9 -12 C-11 -1 11 -1 9 12 M9 -12 C11 0 -11 -1 -9 12',fill,night?4:7.5))))
   const bits=move(-7,-80,turn(9,0,0,stroke('M-12 -2 Q0 5 12 -2',fill,10)))+dot(18,-80,4.1,mute)+dot(30,-76,2.7,fill)+dot(-28,74,3.6,fill)+dot(-39,69,5,mute)+dot(-97,-4,4.7,mute)+dot(-96,8,2.8,fill)
   body+=move(...p(x,0),turn(180*j,0,0,X+(night?'':bits)))
   body+=format(fmt(j?m:h),night?92:95,171,...p(x,0),color,night?'night':'soft',.046)
 }
 return body
}

module.exports={mitosis}
if(require.main===module){
 fs.mkdirSync("build",{recursive:true})
 for (const mode of ['Active','AOD']) {
   const body=mitosis(10,9,42,mode==='AOD')
   const out='build/Mitosis-'+mode
   render(body,out,2400)
   fs.writeFileSync(out+'.svg','<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 480" width="480" height="480">'+body+'</svg>')
 }
}
