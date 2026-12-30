from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import math,json
from metric_preview import fixture
root=Path(__file__).resolve().parent.parent;d=root/'res/drawable-nodpi';pr=root/'previews';pr.mkdir(exist_ok=True)
bounds=json.loads((root/'source/pair_bounds.json').read_text());palettes=[['#F3F6E9','#D6ED89','#AECAB7','#38463C'],['#F2F3FA','#B7D8FF','#D3BFF5','#333E50']]
half=109+25*math.pi+8
def sat(x):return min(1,max(0,x))
def smooth(x):return sat(x)**2*(3-2*sat(x))
def mix(a,b,t):return '#'+''.join(f'{math.floor(int(a[i:i+2],16)+(int(b[i:i+2],16)-int(a[i:i+2],16))*t+.5):02X}' for i in (1,3,5))
def route(u):
 dist=abs(u)*half;sgn=-1 if u<0 else 1;a=min(math.pi/2,max(0,(dist-109)/50))
 return 240+sgn*(min(109,dist)+50*math.sin(a)),240+sgn*(50*(1-math.cos(a))+max(0,dist-109-25*math.pi))
def schedule(h,m,s,train,walk,lead,buffer,ambient,enabled=True):
 until=(train-(h*60+m)+1440)%1440
 visible=enabled and 0<until<=walk+buffer+lead
 remain=until if ambient else max(0,until-s/60)
 before=sat((remain-walk-buffer)/lead);walking=sat((walk+buffer-remain)/walk)
 take=smooth((walk+buffer-remain)/.28);arrival=smooth((walking-.855)/.145)
 leave=(train-walk-buffer+1440)%1440
 state='rest' if not visible else 'home' if until>walk+buffer else 'leave' if until==walk+buffer and (ambient or s<17) else 'train' if walking>=1 else 'walk'
 return dict(until=until,visible=visible,before=before,walking=walking,take=take,arrival=arrival,leave=leave,state=state,remain=remain)
def clock(n):return f'{n//60:02d}:{n%60:02d}'
def render(h=10,m=9,s=0,aod=False,theme=0,train=623,walk=8,lead=12,buffer=0,scale=1,enabled=True,mode24=True,gait=True,metric=None):
 im=Image.new('RGBA',(480*scale,480*scale),'black')
 paper,key,mint,muted=palettes[theme];ink='#B7BDB6' if aod else paper;lime='#A9B697' if aod else key;rail='#82958D' if aod else mint;dim=mix(muted,lime,.23)
 st=schedule(h,m,s,train,walk,lead,buffer,aod,enabled);show=st['visible'];bef=st['before'];wlk=st['walking'];tk=st['take'];ar=st['arrival'];remain=st['remain']
 def pic(name,x,y,w,h,color=None,alpha=1,shrink=1):
  a=Image.open(d/(name+'.png')).convert('RGBA')
  if color:
   mask=a.getchannel('A');a=Image.new('RGBA',a.size,color);a.putalpha(mask)
  if alpha<1:a.putalpha(a.getchannel('A').point(lambda v:round(v*max(0,alpha))))
  if shrink<=0:return
  dx=x+w*(1-shrink)/2;dy=y+h*(1-shrink)/2
  a=a.resize((max(1,round(w*scale*shrink)),max(1,round(h*scale*shrink))),Image.Resampling.LANCZOS)
  im.alpha_composite(a,(round(dx*scale),round(dy*scale)))
 def label(t,x,y,color):
  f=ImageFont.truetype(str(root/'res/font/googlesans_medium.ttf'),28*scale);p=ImageDraw.Draw(im);p.text((x*scale,y*scale),t,font=f,fill=color,anchor='mm')
 for row,val in [(0,h if mode24 else h%12 or 12),(1,m)]:
  name=('night' if aod else 'pair')+'_'+str(val);l,t,R,B=bounds[name];cx=(264 if row==0 else 216) if show else 240;cy=(137 if row==0 else 343) if show else (153 if row==0 else 327);pic(name,cx-114+l,cy-72+t,R-l,B-t,ink if row==0 else lime)
 if show:
  suf='n' if aod else 'a';pic('left_'+suf,75,176,172,72,lime)
  if st['until']<=walk+buffer:pic('left_'+suf,75,176,172,72,dim)
  else:pic('dash_'+suf+'_'+str(round(bef*20)),75,176,172,72,dim)
  pic('right_'+suf,233,233,174,72,rail);pic('right_'+suf,233,233,174,72,lime,tk)
  if not aod and st['until']>walk+buffer:
   offset=(30+(half-70)*bef)/half;x,y=route(-offset);fade=sat(bef/.063);pic('cursor_cut',x-14,y-14,28,28,alpha=fade);pic('cursor_dot',x-14,y-14,28,28,ink,fade)
  if aod:pic('node_n',229,229,22,22,alpha=tk)
  else:pic('node_disc',229,229,22,22,lime,tk);pic('node_center',229,229,22,22,alpha=tk)
  if aod:pic('home_n_l',47,148,68,68);pic('home_n_m',47,148,68,68,alpha=tk)
  else:pic('badge_disc',47,148,68,68,lime);pic('badge_disc',47,148,68,68,rail,tk);pic('home_icon',47,148,68,68)
  if st['state']=='home':pic('count_'+str(min(45,math.ceil(remain-walk-buffer))),60,111,82,32,lime)
  elif st['state']=='leave':pic('now',60,111,82,32,lime)
  else:label(clock(st['leave']),100,126,rail)
  label(clock(train),380,354,rail)
  if aod:pic('train_n_m',365,264,68,68);pic('train_n_l',365,264,68,68,alpha=ar)
  else:pic('badge_disc',365,264,68,68,rail);pic('badge_disc',365,264,68,68,lime,ar);pic('train_icon',365,264,68,68)
  if ar<.999:
   x,y=route(.68*wlk+.24*ar);z=1-ar
   if aod:pic('walker_n',x-32,y-32,64,64,shrink=z)
   else:
    j=round((wlk*6%1)*16)%16 if gait and wlk>0 else 0
    pic('walker_cut',x-32,y-32,64,64,shrink=z);pic('walker_disc',x-32,y-32,64,64,lime,shrink=z);pic(f'gait_{j:02}',x-32,y-32,64,64,shrink=z)
 if metric:fixture(im,(182,426,116,28),metric,scale,lime,'#253128')
 return im
for aod,mode in [(False,'active'),(True,'ambient')]:
 im=render(aod=aod,enabled=False);im.save(pr/(mode+'.png'));render(aod=aod,scale=2,enabled=False).save(pr/(mode+'-960.png'));im.resize((160,160),Image.Resampling.LANCZOS).save(pr/(mode+'-160.png'))
 if not aod:render(11,1,28,enabled=False).save(d/'preview.png')
 for title,opts in [('iris',dict(theme=1)),('leave',dict(m=15)),('walk',dict(m=19,s=36)),('departure',dict(m=23)),('midnight',dict(h=23,m=58,train=5,walk=6,lead=10,buffer=0)),('platform',dict(m=20,buffer=2)),('metric',dict(metric={'type':'short','text':'18 °C','icon':'cloud'}))]:
  render(aod=aod,**opts).save(pr/f'{title}-{mode}.png')
# Deterministic current-time schedule model tests (no fake route data or location).
assert schedule(10,9,0,623,8,12,0,False)['state']=='home'
assert schedule(10,15,0,623,8,12,0,False)['state']=='leave'
assert schedule(10,19,36,623,8,12,0,False)['state']=='walk'
assert schedule(10,23,0,623,8,12,0,False)['state']=='rest'
assert schedule(23,58,0,5,6,10,0,False)['state']=='home'
assert schedule(23,59,0,5,6,10,0,False)['state']=='leave'
assert schedule(0,1,0,5,6,10,0,False)['state']=='walk'
assert schedule(0,5,0,5,6,10,0,False)['state']=='rest'
assert schedule(10,20,0,623,8,12,5,False)['state']=='train'
assert not schedule(10,9,0,623,8,12,0,False,False)['visible']
for h,m in [(0,0),(8,58),(11,11),(12,0),(23,59),(10,9),(10,30),(13,59)]:
 for aod in [False,True]:
  im=render(h,m,aod=aod);assert im.size==(480,480)
print('Passage schedule tests passed; all states generated')
