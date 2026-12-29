// SPDX-License-Identifier: GPL-3.0-or-later
// Pip native WFF asset generator. The fur, water and clock paths are derived
// directly from the supplied original renderer; no downloaded clock artwork.
const {createCanvas}=require('@napi-rs/canvas')
const fs=require('node:fs'), path=require('node:path')
const source=require('./studio.cjs')
const {water,head,body,paw,pearl,arcStrokes,oval,svg,local,disc,glow,grad,ramp,tau,mod,mix,stamp,line}=source.native
const {sin,cos,exp,min,max,abs,PI,floor}=Math
const stage=process.argv[2]
if(!stage) throw Error('Usage: node native-assets.cjs /absolute/stage')
const out=path.join(stage,'res/drawable-nodpi')
const previews=path.join(stage,'previews')
fs.mkdirSync(out,{recursive:true}); fs.mkdirSync(previews,{recursive:true})
const imgs={}
function asset(name,w,h,fn){
 const cv=createCanvas(w,h), c=cv.getContext('2d')
 fn(c); imgs[name]=cv
 fs.writeFileSync(path.join(out,name+'.png'),cv.toBuffer('image/png')); return cv
}
function place(c,name,x,y,w=imgs[name].width,h=imgs[name].height){c.drawImage(imgs[name],x,y,w,h)}
function centered(c,name,x,y,scale=1){
 const w=imgs[name].width*scale,h=imgs[name].height*scale
 place(c,name,x-w/2,y-h/2,w,h)
}
function trans(c,name,x,y,a,ox,oy){
 local(c,x,y,a,()=>place(c,name,-ox,-oy))
}
function alpha(c,v,draw){if(v<=0)return;c.save();c.globalAlpha*=v;draw();c.restore()}
function circle(c){c.beginPath();c.arc(240,240,240,0,tau);c.clip();}
asset('pip_water',480,480,water)
asset('pip_vignette',480,480,c=>disc(c,240,249,260,glow(c,240,249,260,'#00162500','#00152500','#00182578')))
asset('pip_body_shadow',360,302,c=>oval(c,180,151,180,151,glow(c,180,149,180,'#000f10c6','#03191a91','#06282700')))
asset('pip_head_shadow',204,86,c=>oval(c,102,43,102,43,glow(c,98,26,96,'#260f0bc0','#381d1073','#2c130500')))
asset('pip_body',264,328,c=>{c.translate(132,164);body(c)})
asset('pip_head',288,224,c=>{c.translate(144,111);head(c)})
asset('pip_paw',84,116,c=>{c.translate(42,58);paw(c)})
asset('pip_eye_base',40,44,c=>{
 c.translate(20,22)
 oval(c,0,0,17,18,grad(c,0,-17,0,19,'#2e150f','#75452a','#e2aa6e'))
 oval(c,0,0,15,15.8,grad(c,0,-14,0,16,'#100d0d','#140c09','#66321d'))
})
asset('pip_eye_iris',40,44,c=>{
 c.translate(20,22)
 disc(c,0,-2,12,'#0d0b0c')
 oval(c,-4,-8,4.8,4.1,'#fff9e8',-.5)
 disc(c,7,2,2.2,'#ffeab2')
})
asset('pip_eye_lid',40,44,c=>{c.translate(20,22);oval(c,0,10,5,1.35,'#ebac6e9e')})
asset('pip_eye_closed',40,44,c=>{c.translate(20,22);c.lineCap='round';svg(c,'M-14 0 Q0 13 14 0','#342019',4.3)})
asset('pip_pearl',174,174,c=>pearl(c,87,87,33))
asset('pip_pearl_halo',194,194,c=>disc(c,97,97,97,glow(c,97,97,97,'#ffefe31a','#ffb93824','#ffb21800')))
asset('pip_flare',136,136,c=>disc(c,68,68,68,glow(c,68,68,68,'#fffad8','#ffc1405a','#ffc50000')))
asset('pip_firefly',32,32,c=>{disc(c,16,16,16,glow(c,16,16,16,'#fbec6b73','#d7f67600'));disc(c,16,16,4*.59,'#fff7be')})
// Native masks are the same strokes/line caps from arcTime().
for(let a=0;a<2;a++)for(let d=0;d<10;d++)
 asset('pip_digit_'+a+'_'+d,76,82,c=>{
   c.translate(38,41);c.scale(.81,.88);c.lineCap='round';c.lineJoin='round'
   c.strokeStyle='#ffffff';c.lineWidth=a?5.3:17.4;c.stroke(arcStrokes[d])
 })
asset('pip_ambient_otter',270,170,c=>{
 c.translate(135,100);c.rotate(-.09);c.lineCap='round'
 svg(c,'M-88 -51 Q-126 -85 -113 -28 Q-128 5 -102 41 M88 -51 Q126 -85 113 -28 Q128 5 102 41 M-85 -55 Q0 -121 85 -55','#76573a',2)
 for(let s of [-1,1])local(c,s*52,-9,0,()=>svg(c,'M-14 0 Q0 13 14 0','#c39f7a',4))
 oval(c,0,13,16,10,'#946d4c')
 svg(c,'M0 20 V29 Q-8 41 -18 34 M0 29 Q8 41 18 34','#ae805a',2.4)
 for(let s of [-1,1])for(let i=0;i<3;i++)line(c,s*52,27+8*i,s*106,18+15*i,'#795f43',1.7)
})
// Source foreground waves all have a common 10π s period. Forty thin strips,
// crossfaded at runtime, retain their motion without full-frame animation assets.
const PERIOD=10*PI,N=40,Y=400
function waves(c,t){
 for(let k=0;k<7;k++){
  let y=417+15*k+2*sin(t*2+k)
  c.fillStyle=grad(c,0,y,0,y+31,'#065a691c','#0239475a')
  c.beginPath();c.moveTo(0,y)
  for(let x=0;x<=485;x+=4)c.lineTo(x,y+sin(x*.06+k+t*1.2)*5+cos(.025*x+t)*6)
  c.lineTo(490,500);c.lineTo(0,500);c.fill()
  c.strokeStyle='#9ce8e429';c.lineWidth=1.3;c.stroke()
 }
}
for(let i=0;i<N;i++)asset('pip_wave_'+i,480,480-Y,c=>{c.translate(0,-Y);waves(c,i*PERIOD/N)})
function tinted(c,name,x,y,a,color){
 // Native tintColor applies color through source alpha, matching SRC_IN.
 const cv=createCanvas(imgs[name].width,imgs[name].height), cc=cv.getContext('2d')
 cc.drawImage(imgs[name],0,0);cc.globalCompositeOperation='source-in';cc.fillStyle=color;cc.fillRect(0,0,cv.width,cv.height)
 local(c,x,y,a,()=>c.drawImage(cv,-cv.width/2,-cv.height/2))
}
function nativeDigits(c,time,aod,palette){
 const read=stamp(time), offsets=[-.776,-.273,.273,.776]
 if(read[0]==='1') offsets[0]+=.067
 for(let j=0;j<4;j++){const a=offsets[j];tinted(c,'pip_digit_'+(aod?1:0)+'_'+read[j],240+sin(a)*179,240-cos(a)*179,a*.85,aod?palette[2]:palette[0])}
 disc(c,240,51,8.8,aod?palette[3]:palette[1])
 disc(c,240,82,8.8,aod?palette[3]:palette[1])
}
const P=['#fff9e6','#ffdd67','#b3c2bf','#b99456']
function fixture(time,aod=false,palette=P,motion=true){
 const cv=createCanvas(480,480), c=cv.getContext('2d')
 circle(c);c.fillStyle='#000';c.fillRect(0,0,480,480)
 if(aod){nativeDigits(c,time,true,palette);place(c,'pip_ambient_otter',105,150);disc(c,240,365,24,'#ad8e5f',1.7);return cv}
 const now=motion?time:30,t=mod(now,60)
 place(c,'pip_water',0,0)
 const wave=mod(now/3,1)
 for(let j=0;j<5;j++){
  const a=(j+wave)/5
  alpha(c,sin(PI*a),()=>oval(c,232,343,132+a*119,79+a*115,'#a3fbd938',-.22,1.8))
 }
 for(let j=0;j<22;j++){
  const x=240+cos(j*5.6+.18)*201+sin(.9*now+j)*4,
        y=282+sin(j*5.6)*152+4*cos(j+1.2*now),r=3+cos(j+1.7*now)
  alpha(c,.65+.35*cos(now*2+j),()=>centered(c,'pip_firefly',x,y,r/4))
 }
 place(c,'pip_vignette',0,0);nativeDigits(c,time,false,palette)
 const rise=ramp(t,57.3,60),drop=ramp(t,0,2.7),up=rise+1-drop,
      flight=rise>0?1:drop<1?-1:0,reach=sin(PI*up)
 const blink=max(1-ramp(abs(t%5-3),.035,.16),1-ramp(min(t,60-t),.24,.52))
 const rock=.06*sin(now*tau/5),bob=4*sin(now*tau/4),x=241+sin(now*tau/6)*5,
      hx=x-6+6*flight*reach,hy=249+bob+20*up,by=374+bob
 centered(c,'pip_body_shadow',x,337)
 trans(c,'pip_body',x+12,420+bob,rock+.13,132,164)
 centered(c,'pip_head_shadow',hx+4,hy+86)
 local(c,hx,hy,-.086+rock+.12*flight*reach,()=>{
   place(c,'pip_head',-144,-111)
   for(let s of [-1,1])local(c,s*56,-9-up*4,0,()=>{
     if(1-blink<.16){centered(c,'pip_eye_closed',0,0);return}
     c.scale(1,1-blink);centered(c,'pip_eye_base',0,0)
     centered(c,'pip_eye_iris',flight*reach*2.8,0);centered(c,'pip_eye_lid',0,0)
   })
 })
 const px=mix(x,240,up)+flight*(160*reach+22*sin(tau*up)),
       py=mix(by,82,up)-12*reach-14*sin((up-.55)*PI)*reach+24*ramp(up,.65,.85)*(1-ramp(up,.85,1))
 const flare=exp(-Math.pow(min(t,60-t)*5,2))
 alpha(c,flare,()=>centered(c,'pip_flare',240,82))
 centered(c,'pip_pearl',px,py,mix(33,8.8,ramp(up,0,.82))/33)
 centered(c,'pip_pearl_halo',px,py)
 for(let s of [-1,1])trans(c,'pip_paw',x+s*(52+reach*24+up*10),by+27-reach*33-up*8,-s*(.49-.35*reach)+rock,42,58)
 const f=mod(now,PERIOD)*N/PERIOD,idx=floor(f),frac=f-idx
 alpha(c,1-frac,()=>place(c,'pip_wave_'+idx,0,Y));alpha(c,frac,()=>place(c,'pip_wave_'+((idx+1)%N),0,Y))
 return cv
}
const canonical=18*3600+29*60+54
for(const [name,time,aod] of [['active',canonical,false],['flight',18*3600+29*60+58.8,false],['ambient',canonical,true],['catch',18*3600+30*60+1.2,false]]){
 const cv=fixture(time,aod);fs.writeFileSync(path.join(previews,name+'.png'),cv.toBuffer('image/png'))
 const original=createCanvas(480,480)
 source.draw(original.getContext('2d'),480,{face:'Pip',time,ambient:aod})
 fs.writeFileSync(path.join(previews,'original-'+name+'.png'),original.toBuffer('image/png'))
 if(name==='active')fs.writeFileSync(path.join(out,'preview.png'),cv.toBuffer('image/png'))
}
