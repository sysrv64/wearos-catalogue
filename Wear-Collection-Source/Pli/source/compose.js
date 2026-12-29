const {box,move,group,rotate,render,ring,dot,line,path,opacity,pad,fs,rad}=require('./core')
const {text,bell,faceList}=require('./face')
const ink='#1B1815',ver='#DB3912',red='#F65932'
function hour(h,m,index=0,ambient=false){
 let g='',font=faceList[index]
 const sz=index===0?99:index===5?90:94
 const wid=index===0?130:127
 const c=ambient?'#D5D1C2':ink
 const t=(str,x)=>text(str,font,x,240,sz,wid,c,index===0?.085:.058)
 function set(v,x){
   let val=t(pad(v),x)
   if(index===0)val=val.replaceAll('stroke="none" stroke-width="0"','stroke="'+c+'" stroke-width="'+(ambient?9:14)+'"')
   return val
 }
 g+=set(h,151)+set(m,329)
 for(let j of [-1,1])g+=dot(240,240+j*18,ambient?4.8:5.5,c)
 return g
}
function dial(h,m,left=22,id=0,R=181,night=false,amin=m){
 const dateColor=night?'#9B968D':ink
 let g=''
 if(night){
  g+=dot(240,240,240,'#000')
  for(let i=0;i<60;i++){
   const live=i<left
   if(!live)continue
   const tick=path('M240 15 L240 49','none',red,i%5===0?3.1:1.8)
   const side=path('M240 15 L236 52 L240 49 Z','#772B19')
   g+=rotate((m+i+.5)*6,240,240,side+tick)
  }
 }
 g+=hour(h,m,id,night)
 const figure=night?'#A8A29A':ink
 g+=text('SUN','inter7',212,124,15,54,figure,.168)+dot(253,124,2.3,figure)+text('27','inter7',282,124,15,29,figure,.082)
 if(left>0){
  let txt=text(left+' MIN','inter7',260,352,17,89,figure,.124)
  g+=bell(191,352,night?red:ver)+txt
  g+=rotate(6*(m+left),240,240,line(240,240-R-1,240,240-R+12,night?red:ver,3.2))
 }
 g+=rotate(6*amin,240,240,path('M240 '+(240-R-6)+'l-7.4 17h14.8Z',night?'#F7F2E7':ink))
 return g
}
module.exports={dial,hour}
