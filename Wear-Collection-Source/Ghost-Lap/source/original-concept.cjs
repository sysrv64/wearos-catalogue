/*
 * Ghost Lap — standalone vector preview, not watch firmware.
 * Requires Node.js 22+, sharp 0.35.6, and FFmpeg with libx264 for video.
 * npm install sharp@0.35.6
 * node Ghost-Lap.cjs                 # active and ambient PNGs
 * node Ghost-Lap.cjs --video         # also render a 13-second MP4
 * node Ghost-Lap.cjs --frame 4.3     # one preview at a time in seconds
 * All output goes into the current directory.
 * The sequence is a scripted race against the previous day. No data is collected.
 * The main digits, icons and runners are geometry. The small labels use the
 * embedded DM Sans Bold outline subset, licensed at the bottom of this file.
 */
// Ghost Lap • coded design study for a round display, 480 logical units.
const sharp=require('sharp')
const {sin, cos, PI, floor, max, min, round, abs}=Math
const letters = glyphData()
const font='dm-sans'
const rad=a=>a*PI/180
const sat=t=>max(0,min(t,1))
const smooth=t=>sat(t)**2*(3-2*sat(t))
const ramp=(t,a,b)=>smooth((t-a)/(b-a))
const seq=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('')
const pos=(a,r)=>[240+r*sin(rad(a)),240-r*cos(rad(a))]
const group=(x,d)=>'<g transform="'+x+'">'+d+'</g>'
const alpha=(t,d)=>t<=0?'':t>=1?d:'<g opacity="'+sat(t)+'">'+d+'</g>'
const rot=(a,x,y,s)=>group('rotate('+a+' '+x+' '+y+')',s)
const turn=(a,s)=>rot(a,240,240,s)
const scale=(x,y,s)=>group('scale('+x+' '+y+')',s)
const move=(x,y,s)=>group('translate('+x+' '+y+')',s)
const rect=(x,y,w,h,r,c)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+c+'"/>'
const circle=(x,y,r,c)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>'
const path=(d,c='none',s='none',w=0,cap='round')=>'<path d="'+d+'" fill="'+c+'" stroke="'+s+'" stroke-width="'+w+'" stroke-linejoin="round" stroke-linecap="'+cap+'"/>'
const line=(p,q,c,w,cap)=>path('M'+p+'L'+q,'none',c,w,cap)
const arc=(r,a,b,c,w,cap)=>b<=a?'':path('M'+pos(a,r)+'A'+r+' '+r+' 0 '+(b-a>180?1:0)+' 1 '+pos(b,r),'none',c,w,cap)
const rgb=(c)=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16))
const mix=(a,b,t)=>'#'+rgb(a).map((x,i)=>round(x+(rgb(b)[i]-x)*sat(t)).toString(16).padStart(2,'0')).join('')
const fmt=n=>n.toLocaleString('en-US')
function label(str,x,y,h,c,gap=.08,face=font,anchor=0){
 const raw=letters[face],k=h/raw.H[1][3]
 let s='',dx=0
 for(const ch of String(str)){
 if(ch===' '){dx+=h*.36;continue}
 let [d,[l,b,r,t]]=raw[ch]
 let extra="0123456789".includes(ch)?(raw["0"][1][2]-raw["0"][1][0]-r+l)*k/2:0
 let offset='-+'.includes(ch)?(t+b)*k*.5:h*.5
 s+=move(dx+extra-l*k,offset,scale(k,-k,path(d,c)))
 dx+=(r-l)*k+gap*h+2*extra
 }
 return move(x-(dx-h*gap)*(1-anchor)*.5,y,s)
}
const active='#D6FF36',past='#64ADFF',ink='#05070A',text='#F8FBFF'
function runner(phase,c,size=1){
  // Interpolate opposing limbs through push-off, flight and recovery.
  const a=cos(phase*2*PI),z=sin(phase*2*PI),bounce=-1.15*a*a
  let s=circle(4,-9.55+bounce,2.88,c)
  const joint=(p,q,r,w)=>path('M'+p+'L'+q+'L'+r,'none',c,w)
  const hip=[-2,1+bounce]
  for(let f of [-1,1]) {
    const u=f*a, h=f*z
    const k=[.45+5*u+1.6*h,6-4.4*max(u,0)+bounce]
    const foot=[-3.9+9.2*u-4*h,10-6.9*max(-u,0)-1.65*h+bounce]
    const elbow=[1-7*u,-2.6-2.7*u+bounce]
    const fist=[1.35-10.6*u,-4.9+3.3*u+bounce]
    s+=joint(hip,k,foot,3.15)
    s+=joint([1.3,-4.2+bounce],elbow,fist,2.8)
  }
  s+=line(hip,[1.2,-4.7+bounce],c,5.25)
  return scale(size,size,s)
}
function shoe(c){
 const sole=path('M-4.25 -2.5C-4.25 -12.5 5.4 -11.3 5.4 -4.6C5.4 .3 3 2.3 3 4.2 H-3.7Q-4.25 1 -4.25 -2.5 M-3.6 6H3V7Q3 11 -0.3 11Q-3.6 11 -3.6 7Z',c)
 return move(6,-3,rot(14,0,0,sole))+move(-6,3,rot(-14,0,0,scale(-1,1,sole)))
}
function flag(){
 return seq(18,i=>{let y=floor(i/3),x=i%3;return rect(231+6*x,11+5.3*y,5.94,5.25,.74,(x+y)%2?'#34383F':'#EFF2F8')})
}
function rail(r,f,c,t,inner){
 const a=5.7,b=354.3,angle=a+(b-a)*f
 let s=arc(r,a,b,mix('#121318',c,.076),15)
 let track=inner?'url(#ice)':'url(#lime)'
 s+=arc(r,a,angle,track,15)
 s+=seq(99,i=>{
  let theta=a+(b-a)*(i+1)/100
  let big=(i+1)%5===0
  if(abs(theta-angle)<4.4)return ''
  if(inner&&!big)return ''
  let color=theta>angle?mix('#18191C',c,big?.50:.28):mix(ink,c,big?.48:.71)
  return turn(theta,rect(240-(big?1.15:.83),240-r-(big?5:3.1),big?2.3:1.66,big?10:6.2,1,color))
 })
 return s
}
const box=(x,y,w,h,r)=>{
 r=Math.min(r,w/2,h/2)
 return 'M'+(x+r)+' '+y+'H'+(x+w-r)+'q'+r+' 0 '+r+' '+r+'V'+(y+h-r)+'q0 '+r+' '+(-r)+' '+r+'H'+(x+r)+'q'+(-r)+' 0 '+(-r)+' '+(-r)+'V'+(y+r)+'q0 '+(-r)+' '+r+' '+(-r)+'Z'
}
const shape=(d,c)=>'<g fill-rule="evenodd">'+path(d,c)+'</g>'
// Custom time glyphs, independent of installed fonts.
function num(n,w,h,c){
 if(n==='1')return scale(w/48,h/90,path('M1 13L28 0H48V90H25V25L1 36Z',c))
 if(n==='0')return shape(box(0,0,w,h,28)+box(21,19,w-42,h-38,11),c)
 if(n==='8')return scale(w/78,h/90,shape('M24 0 H54Q76 0 76 21V28Q76 39 66 44Q78 48 78 61V67Q78 90 55 90H23Q0 90 0 67V61Q0 48 12 44Q2 39 2 28V21Q2 0 24 0Z'+box(22,17,34,19,7)+box(20.5,53,37,19.5,7),c))
 if(n==='9')return scale(w/78,h/90,shape('M26 0H52Q78 0 78 26V63Q78 90 51 90H5V72H48Q57 72 57 63V59H24Q0 59 0 35V24Q0 0 26 0Z'+box(20,18,37,24,8),c))
 if(n==='2')return path('M0 0H53Q78 0 78 24V31Q78 49 56 52L27 57Q21 58 21 65V71H78V90H0V63Q0 43 20 40L50 34Q57 33 57 27Q57 19 49 19H0Z',c)
 if(n==='3')return path('M0 0H52Q76 0 76 20V28Q76 40 65 44Q78 48 78 61V67Q78 90 54 90H0V71H48Q56 71 56 64V61Q56 54 48 54H17V36H47Q54 36 54 29V26Q54 19 47 19H0Z',c)
 if(n==='4')return shape('M36 0H68V52H78V71H68V90H47V71H0V49ZM47 17L21 52H47Z',c)
 if(n==='5')return path('M2 0H76V19H22V34H54Q78 34 78 58V66Q78 90 54 90H0V71H48Q57 71 57 63V60Q57 52 48 52H2Z',c)
 if(n==='6')return rot(180,39,45,num('9',w,h,c))
 if(n==='7')return path('M0 0H78V19L42 90H17L54 20H0Z',c)
}
function time(t,minute,night,roll=0){
 const digitColor=night?'#9EA9B3':'url(#ivory)'
 let s='',x=0
 for(let [j,n] of [...('10:0'+minute)].entries()){
  if(n===':'){
   const col=night?'#717F8A':mix('#8C959F',text,.55+.45*cos(2*PI*t))
   s+=circle(x+7,28,7,col)+circle(x+7,62,7,col);x+=26;continue
  }
  const w=j===0?48:78
  let glyph=num(n,w,90,digitColor)
  if(n==='1'&&j>0)glyph=move(12,0,num(n,50,90,digitColor))
  if(j===4&&roll>0){
   let prev=num(String(+n-1),w,90,digitColor)
   if(n==='2')prev=move(12,0,num('1',50,90,digitColor))
   glyph='<g clip-path="url(#window)">'+move(0,-104*roll,prev)+move(0,104*(1-roll),glyph)+'</g>'
  }
  s+=move(x,0,glyph)
  x+=w+9
 }
 return move(240-(x-9)*.455,204,scale(.91,.8,s))
}
function history(c){
 return path('M-10.3 -2A10.5 10.5 0 1 1 -9 5','none',c,2.8)+path('M-14 -7L-11 -.5L-5.3 -5Z',c,c,1.4)+path('M0 -5V0L4 3','none',c,2)
}
// The watch advances through a little over eight minutes of simulated activity.
// Each lap represents 10,000 steps. Match each sample to yesterday's local time.
function frame(t){
 const k=ramp(t,1.3,9.3)
 const total=round(5040+k*1208),old=round(5366+k*120)
 const current=5040+k*1208, ghost=5366+k*120, delta=total-old
 const lead=delta>=0?active:past
 const equal=1-ramp(abs(delta),0,218)
 const aod=ramp(t,10.5,11.6)
 const mins=k*8.25,m=floor(mins)
 const shift=m>0?smooth((mins-m)/.18):0
 let s=circle(240,240,240,'#000')
 let lit=circle(240,240,240,'url(#ground)')+circle(240,240,176,'url(#dial)')+circle(240,240,174,'url(#mesh)')
 const angleA=5.7+348.6*current/10000, angleB=5.7+348.6*ghost/10000
 lit+=rail(222,current/10000,active,t,false)+rail(196,ghost/10000,past,t,true)+flag()
 for(let j of [1,0]){
   const R=j?196-6*equal:222+1.95*equal
   const [x,y]=pos(j?angleB:angleA,R)
   lit+=circle(x,y,18.4,ink)+circle(x,y,15.82,j?past:active)+move(x,y,scale(-1,1,runner(t*(j?.828:1.11)+(j?0:.28),ink,.81)))
 }

 for(let j of [0,1]){
  const x=j?301:179
  lit+=move(x,108,j?history(past):shoe(active))
  lit+=label(fmt(j?old:total),x,147,23.75,text,.061)
 }
 lit+=time(t,m,false,shift)
 const pulse = Math.sin(PI*ramp(t,4.20,4.98))**2
 lit+=label('MON 28',240,309,18,'#D7DADE',.07)
 const msg=delta<0?'BEHIND':delta>0?'AHEAD':'LEVEL'
 const count=String(abs(delta)),width=count.length*17
 const shiftX=msg==='AHEAD'?0:-3
 const cap=delta===0?53:82
 // The gap changes color at the pass. Group the two values as one unit.
 let badge=rect(-cap,-22,2*cap,44,22,mix('#0E1216',lead,.12+.12*pulse))
 if (delta===0)badge+=label('LEVEL',0,0,15,lead,.06)
 else {
   badge+=label(count,-37+shiftX,0,21,lead,.04)
   badge+=label(msg,6+width*.5+shiftX,0,14,lead,.056)
 }
 lit+=move(240,363,scale(1+.04*pulse,1+.04*pulse,badge))
 let dark=time(t,8,true)+label('MON 28',240,309,18,'#7C8998',.07)
 dark+=arc(222,5.7,angleA,'#798D2E',3.5)+arc(196,5.7,angleB,'#39639A',3.5)
 dark+=circle(...pos(angleA,222),6.4,active)+circle(...pos(angleB,196),6.4,past)
 dark+=move(185,140,shoe('#7A9357'))+label(fmt(total),257,140,22,'#90AD68')
 s+=alpha(1-aod,lit)+alpha(aod,dark)
 return s
}
// Dial materials and the clipping window for the rolling minute wheel.
const defs=`<clipPath id="window"><rect x="-1" y="0" width="81" height="90"/></clipPath><linearGradient id="lime" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#B1FB38"/><stop offset="1" stop-color="#F2FE39"/></linearGradient>
<linearGradient id="ice" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#4F91FF"/><stop offset="1" stop-color="#6ECCFF"/></linearGradient>
<linearGradient id="ivory" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#E1E8F4"/><stop offset=".9" stop-color="#FFFFFF"/></linearGradient>
<linearGradient id="ground" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#090B10"/><stop offset="1" stop-color="#111317"/></linearGradient>
<linearGradient id="dial" x1="0" y1="1" x2=".3" y2="0"><stop stop-color="#101114"/><stop offset=".54" stop-color="#191B1F"/><stop offset="1" stop-color="#202227"/></linearGradient>
<pattern id="mesh" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.3" fill="#07090d" opacity=".52"/></pattern>`
function svg(t,n){
 return '<svg xmlns="http://www.w3.org/2000/svg" width="'+n+'" height="'+n+'" viewBox="0 0 480 480"><defs>'+defs+'</defs>'+frame(t)+'</svg>'
}
const {spawn}=require('node:child_process')
const {once}=require('node:events')
async function still(seconds,file) {
  await sharp(Buffer.from(svg(seconds,3600))).resize(2400).png().toFile(file)
}
async function movie() {
  const fps=60, frames=13*fps, size=1440, chunk=8
  const args=['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
    '-s',size+'x'+size,'-framerate',String(fps),'-i','pipe:0','-an',
    '-vf','scale=1080:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p',
    '-c:v','libx264','-preset','fast','-threads','4','-crf','14','-colorspace','bt709',
    '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','Ghost-Lap.mp4']
  const proc=spawn('ffmpeg',args,{stdio:['pipe','ignore','inherit']})
  const result=once(proc,'close')
  sharp.concurrency(1)
  for(let i=0;i<frames;i+=chunk) {
    const batch=await Promise.all(Array.from({length:Math.min(chunk,frames-i)},(_,j)=>
      sharp(Buffer.from(svg((i+j)/fps,size))).ensureAlpha().raw().toBuffer()))
    for(const raw of batch) if(!proc.stdin.write(raw)) await once(proc.stdin,'drain')
    if(i%120===0)console.log('Frame',i,'of',frames)
  }
  proc.stdin.end()
  if((await result)[0]) throw Error('FFmpeg could not finish encoding')
}
async function main() {
  if (process.argv[2]==='--frame') {
    const time=Number(process.argv[3])
    if(!(time>=0 && time<=13))throw Error('Use a time between 0 and 13 seconds.')
    return still(time,'Ghost-Lap-Frame.png')
  }
  await still(9.66,'Ghost-Lap-Active.png')
  await still(12,'Ghost-Lap-AOD.png')
  if(process.argv.includes('--video'))await movie()
}
module.exports={frame,svg}
if(require.main===module)main().catch(err=>{console.error(err);process.exit(1)})

/*
Copyright 2014 The DM Sans Project Authors (https://github.com/googlefonts/dm-fonts)

This Font Software is licensed under the SIL Open Font License, Version 1.1.
This license is copied below, and is also available with a FAQ at:
https://scripts.sil.org/OFL


-----------------------------------------------------------
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
-----------------------------------------------------------

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide
development of collaborative font projects, to support the font creation
efforts of academic and linguistic communities, and to provide a free and
open framework in which fonts may be shared and improved in partnership
with others.

The OFL allows the licensed fonts to be used, studied, modified and
redistributed freely as long as they are not sold by themselves. The
fonts, including any derivative works, can be bundled, embedded, 
redistributed and/or sold with any software provided that any reserved
names are not used by derivative works. The fonts and derivatives,
however, cannot be released under any other type of license. The
requirement for fonts to remain under this license does not apply
to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright
Holder(s) under this license and clearly marked as such. This may
include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the
copyright statement(s).

"Original Version" refers to the collection of Font Software components as
distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting,
or substituting -- in part or in whole -- any of the components of the
Original Version, by changing formats or by porting the Font Software to a
new environment.

"Author" refers to any designer, engineer, programmer, technical
writer or other person who contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining
a copy of the Font Software, to use, study, copy, merge, embed, modify,
redistribute, and sell modified and unmodified copies of the Font
Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components,
in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled,
redistributed and/or sold with any software, provided that each copy
contains the above copyright notice and this license. These can be
included either as stand-alone text files, human-readable headers or
in the appropriate machine-readable metadata fields within text or
binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font
Name(s) unless explicit written permission is granted by the corresponding
Copyright Holder. This restriction only applies to the primary font name as
presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
Software shall not be used to promote, endorse or advertise any
Modified Version, except to acknowledge the contribution(s) of the
Copyright Holder(s) and the Author(s) or with their explicit written
permission.

5) The Font Software, modified or unmodified, in part or in whole,
must be distributed entirely under this license, and must not be
distributed under any other license. The requirement for fonts to
remain under this license does not apply to any document created
using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are
not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.

*/
function glyphData(){ return {"dm-sans":{"0":["M352 -12Q257 -12 188.0 34.0Q119 80 82.5 161.5Q46 243 46 350Q46 457 82.5 538.5Q119 620 187.5 666.0Q256 712 352 712Q448 712 516.5 666.0Q585 620 621.5 538.5Q658 457 658 350Q658 243 621.5 161.5Q585 80 516.5 34.0Q448 -12 352 -12ZM352 109Q402 109 440.0 138.5Q478 168 499.5 222.0Q521 276 521 350Q521 425 499.5 478.5Q478 532 440.0 561.0Q402 590 352 590Q302 590 264.0 561.0Q226 532 204.5 478.5Q183 425 183 350Q183 276 204.5 222.0Q226 168 264.0 138.5Q302 109 352 109Z",[46,-12,658,712]],"1":["M155 0V545L31 512V620L213 700H295V0Z",[31,0,295,700]],"2":["M50 0V99Q114 150 174.5 201.0Q235 252 283.0 302.5Q331 353 359.0 401.0Q387 449 387 494Q387 522 377.0 545.5Q367 569 345.5 583.5Q324 598 289 598Q254 598 230.0 582.0Q206 566 194.0 539.5Q182 513 182 480H51Q54 557 86.0 609.0Q118 661 172.0 686.5Q226 712 293 712Q367 712 418.0 684.5Q469 657 495.5 610.0Q522 563 522 502Q522 456 505.5 412.0Q489 368 459.5 326.5Q430 285 393.0 247.0Q356 209 316.0 174.5Q276 140 238 110H539V0Z",[50,0,539,712]],"3":["M300 -12Q232 -12 175.0 13.0Q118 38 84.0 89.0Q50 140 48 218H180Q181 185 195.0 158.5Q209 132 236.0 116.5Q263 101 300 101Q335 101 360.0 115.0Q385 129 398.0 152.0Q411 175 411 205Q411 240 393.5 263.5Q376 287 345.5 299.0Q315 311 276 311H224V422H276Q325 422 358.5 445.0Q392 468 392 514Q392 552 367.5 575.0Q343 598 299 598Q251 598 224.0 570.0Q197 542 194 501H62Q65 567 95.5 614.5Q126 662 178.0 687.0Q230 712 299 712Q372 712 422.5 686.5Q473 661 499.0 618.0Q525 575 525 525Q525 484 509.5 452.0Q494 420 468.0 399.0Q442 378 411 369Q450 361 479.5 338.5Q509 316 525.5 281.0Q542 246 542 200Q542 143 514.5 94.5Q487 46 432.5 17.0Q378 -12 300 -12Z",[48,-12,542,712]],"4":["M389 0V127H45V234L371 700H524V244H615V127H524V0ZM189 244H398V551Z",[45,0,615,700]],"5":["M319 -12Q243 -12 187.5 15.0Q132 42 101.0 89.0Q70 136 65 196H197Q204 157 237.0 130.0Q270 103 320 103Q356 103 383.0 121.0Q410 139 425.0 169.5Q440 200 440 239Q440 279 424.5 308.0Q409 337 382.5 353.0Q356 369 322 369Q279 369 248.5 348.5Q218 328 205 299H74L132 700H525V582H232L203 426Q225 449 262.0 463.5Q299 478 345 478Q402 478 444.0 458.5Q486 439 514.0 405.5Q542 372 556.0 329.5Q570 287 570 240Q570 185 551.5 139.0Q533 93 499.5 59.0Q466 25 420.5 6.5Q375 -12 319 -12Z",[65,-12,570,700]],"6":["M332 -12Q253 -12 198.5 17.0Q144 46 111.5 95.0Q79 144 64.5 204.5Q50 265 50 327Q50 445 83.0 531.0Q116 617 178.0 664.5Q240 712 328 712Q402 712 453.0 683.5Q504 655 532.0 609.0Q560 563 565 510H439Q431 554 402.0 577.5Q373 601 327 601Q284 601 252.0 575.0Q220 549 202.5 497.0Q185 445 182 366Q182 365 182.0 363.0Q182 361 182 360Q198 387 224.0 408.0Q250 429 284.0 441.0Q318 453 356 453Q414 453 464.0 425.0Q514 397 545.0 346.0Q576 295 576 225Q576 162 545.5 107.5Q515 53 460.0 20.5Q405 -12 332 -12ZM324 104Q360 104 387.5 119.0Q415 134 431.0 160.5Q447 187 447 221Q447 257 431.0 283.0Q415 309 387.0 324.0Q359 339 323 339Q288 339 260.0 324.0Q232 309 215.5 282.5Q199 256 199 222Q199 187 215.5 160.5Q232 134 260.5 119.0Q289 104 324 104Z",[50,-12,576,712]],"7":["M111 0 368 585H29V700H506V605L251 0Z",[29,0,506,700]],"8":["M316 -12Q245 -12 186.5 14.0Q128 40 94.0 87.0Q60 134 60 196Q60 239 74.5 274.0Q89 309 115.0 336.0Q141 363 177 377Q132 398 104.5 437.0Q77 476 77 525Q77 574 104.0 617.0Q131 660 184.0 686.0Q237 712 316 712Q395 712 448.0 686.0Q501 660 528.0 617.0Q555 574 555 525Q555 477 527.5 437.5Q500 398 455 377Q491 362 517.5 335.5Q544 309 558.5 274.0Q573 239 573 196Q573 134 538.5 87.0Q504 40 446.0 14.0Q388 -12 316 -12ZM316 101Q378 101 409.0 131.0Q440 161 440 207Q440 258 407.5 287.5Q375 317 316 317Q258 317 224.5 287.5Q191 258 191 207Q191 161 223.0 131.0Q255 101 316 101ZM316 416Q367 416 394.5 442.0Q422 468 422 509Q422 553 394.5 577.5Q367 602 316 602Q266 602 238.0 577.5Q210 553 210 508Q210 468 238.0 442.0Q266 416 316 416Z",[60,-12,573,712]],"9":["M306 -12Q233 -12 182.0 16.5Q131 45 103.5 91.0Q76 137 70 190H196Q205 146 233.5 122.5Q262 99 308 99Q351 99 382.5 124.5Q414 150 432.0 201.5Q450 253 452 329Q452 332 452.0 335.0Q452 338 452 340Q438 314 411.0 292.5Q384 271 350.5 259.0Q317 247 279 247Q222 247 171.0 275.0Q120 303 89.0 354.0Q58 405 58 475Q58 539 89.0 593.0Q120 647 175.0 679.5Q230 712 302 712Q382 712 436.0 683.0Q490 654 522.5 605.0Q555 556 569.5 495.5Q584 435 584 373Q584 256 551.5 169.5Q519 83 457.0 35.5Q395 -12 306 -12ZM311 361Q347 361 374.5 376.0Q402 391 418.5 417.5Q435 444 435 478Q435 513 418.5 540.0Q402 567 374.0 581.5Q346 596 310 596Q275 596 247.0 581.0Q219 566 203.5 540.0Q188 514 188 479Q188 444 203.5 417.5Q219 391 247.0 376.0Q275 361 311 361Z",[58,-12,584,712]],",":["M22 -123 79 131H209L110 -123Z",[22,-123,209,131]],"A":["M22 0 278 700H431L686 0H543L354 546L164 0ZM135 159 171 264H527L562 159Z",[22,0,686,700]],"B":["M69 0V700H356Q429 700 479.0 677.0Q529 654 554.5 613.5Q580 573 580 520Q580 467 557.0 431.0Q534 395 496.5 375.5Q459 356 414 353L430 364Q478 362 515.5 338.5Q553 315 574.5 276.0Q596 237 596 191Q596 135 569.0 92.0Q542 49 491.0 24.5Q440 0 366 0ZM204 110H344Q399 110 429.0 135.0Q459 160 459 207Q459 254 428.0 280.5Q397 307 342 307H204ZM204 408H334Q387 408 414.5 432.0Q442 456 442 500Q442 543 414.5 567.5Q387 592 333 592H204Z",[69,0,596,700]],"D":["M69 0V700H303Q425 700 504.5 656.5Q584 613 622.5 534.5Q661 456 661 350Q661 244 622.5 165.5Q584 87 505.0 43.5Q426 0 303 0ZM204 116H296Q382 116 431.5 144.0Q481 172 502.0 224.5Q523 277 523 350Q523 424 502.0 476.5Q481 529 431.5 557.0Q382 585 296 585H204Z",[69,0,661,700]],"E":["M69 0V700H529V591H204V408H499V303H204V109H529V0Z",[69,0,529,700]],"H":["M510 0V700H645V0ZM69 0V700H204V0ZM185 303V412H533V303Z",[69,0,645,700]],"I":["M69 0V700H204V0Z",[69,0,204,700]],"L":["M69 0V700H204V105H511V0Z",[69,0,511,700]],"M":["M69 0V700H230L444 263L656 700H817V0H682V470L497 98H390L204 470V0Z",[69,0,817,700]],"N":["M69 0V700H204L526 217V700H661V0H526L204 482V0Z",[69,0,661,700]],"O":["M392 -12Q290 -12 212.0 34.0Q134 80 90.0 161.5Q46 243 46 350Q46 457 90.0 538.5Q134 620 212.0 666.0Q290 712 392 712Q495 712 573.0 666.0Q651 620 694.5 538.5Q738 457 738 350Q738 243 694.5 161.5Q651 80 573.0 34.0Q495 -12 392 -12ZM392 109Q456 109 502.5 138.5Q549 168 575.0 222.0Q601 276 601 350Q601 425 575.0 478.5Q549 532 502.5 561.0Q456 590 392 590Q329 590 282.0 561.0Q235 532 209.0 478.5Q183 425 183 350Q183 276 209.0 222.0Q235 168 282.0 138.5Q329 109 392 109Z",[46,-12,738,712]],"V":["M270 0 15 700H159L353 138L548 700H691L436 0Z",[15,0,691,700]]}} }
