const {frame}=require('./display')
const {render}=require('./core')
const {once}=require('events')
const [n,night,begin,end,fps,style]=process.argv.slice(2)
;(async()=>{for(let i=+begin;i<+end;i++){
  const fg=frame(Math.min(12,i/+fps),!!+night,style||'vt')
  const b=render(fg,+n).pixels
  if(!process.stdout.write(b))await once(process.stdout,'drain')
}})()
