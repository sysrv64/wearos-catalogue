const {box,move,group,rotate,render,ring,dot,line,path,opacity,pad,fs,rad}=require('./core')
const letters=require('./letters.json')
const ink='#191815',red='#D73D13',hair='#9C9486'
function text(str,style,x,y,h,w,c,g=.08,outline=0){
 let raw=letters[style]
 const scale=h/raw['0'][1][3]
 let v=[],at=0
 for(const ch of str){
  if(ch===' '){at+=.39*h;continue}
  let [spec,[l,b,r,t]]=raw[ch]
  const p=path(spec,outline?'none':c,outline?c:'none',outline/scale)
  v.push(move(at-l*scale,h/2,group('scale('+scale+' '+(-scale)+')',p)))
  at+=(r-l)*scale+h*g
 }
 at-=h*g
 return move(x,y,group('scale('+Math.min(w/at,1.2)+' 1)',move(-at/2,0,v.join(''))))
}
const faceList=['bodoni-moda4']
function bell(x,y,c){
 return move(x,y,path('M-11 7Q-7 3 -7 -2A7 7 0 0 1 7 -2 Q7 3 11 7Z','none',c,2.2,'stroke-linejoin="round"')+path('M-3 10Q0 14 3 10','none',c,2)+line(0,-11,0,-8,c,2.5))
}
module.exports={text,bell,faceList}
