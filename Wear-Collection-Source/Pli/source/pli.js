const {box,move,group,rotate,render,ring,dot,line,path,opacity,pad,fs,rad,smooth,clamp}=require('./core')
const {dial}=require('./compose')
const {once}=require('events')
const cos=Math.cos,sin=Math.sin
function make(t,n){
 let start=8,end=30,m=8
 const scroll=smooth((t-1.05)/2.88)
 end=8+22*scroll
 start+=smooth((t-5.93)/.20)
 m=t>=6?9:8
 let left=Math.round(end)-m
 const size=smooth((t-.72)/.22)*(1-smooth((t-4.10)/.18))
 const center=rad(6*end)
 const x=240+206*sin(center),y=240-206*cos(center)
 let fg=dial(10,m,left,0,181,false,start)
 if(size>0){
  const scale=.77+.23*size
  const f=move(x,y,group('scale('+scale+')',dot(0,0,20,'#10100F55')+ring(0,0,16,'#FFFFFF',2)+dot(0,0,5,'#FFFFFF')))
  fg+=opacity(size,f)
  const z=(t-.76)/.54
  if(z>=0&&z<1)fg+=opacity(1-z,ring(x,y,15+z*24,'#20201A',1.7))
 }
 if(t>4.09&&t<4.49){
  const p=(t-4.09)/.4
  fg+=opacity(1-p,ring(240,446,13+p*19,'#FFFFFF',2))
 }
 const b=Buffer.alloc(8);b.writeFloatLE(start,0);b.writeFloatLE(end,4)
 return Buffer.concat([b,render(fg,n).pixels])
}
async function main(){
 const sz=+process.argv[2]
 if(process.argv[3]==='movie'){
  for(let i=0;i<=225;i++)if(!process.stdout.write(make(i/30,sz)))await once(process.stdout,'drain')
 }else if(process.argv[3]==='night'){
  const alarm=+process.argv[4]
  fs.writeFileSync(process.argv[5],render(dial(10,alarm,30-alarm,0,181,true),sz).asPng())
 }else process.stdout.write(make(+process.argv[3],sz))
}
main()
