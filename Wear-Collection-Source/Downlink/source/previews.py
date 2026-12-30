from PIL import Image,ImageDraw,ImageFont
from metric_preview import fixture
from pathlib import Path
import datetime,math
root=Path(__file__).resolve().parent.parent
def render(h,m,s=5,aod=False,mode24=True,day=datetime.date(2026,12,27),scale=1,orbit=9,phosphor="original",motion="live",globe="live",status="calendar",battery=76,metric=None):
 d=root/'res/drawable-nodpi';size=480*scale;im=Image.new('RGBA',(size,size),'black')
 def pic(n,x,y,w,h):
  a=Image.open(d/(n+'.png')).convert('RGBA').resize((w*scale,h*scale),Image.Resampling.LANCZOS)
  im.alpha_composite(a,(round(x*scale),round(y*scale)))
 ds=f'{h if mode24 else (h%12 or 12):02d}{m:02d}'
 if not aod:
  pic('sky',0,0,480,480)
  if globe!='hidden':pic(f'globe_{(s*24//60 if globe=="live" else 2):02}',0,320,480,160)
  pic(f'orbit_{(orbit if motion=="live" else 9):03}',0,0,480,158)
  if metric is not None:fixture(im,(90,270,300,54),metric,scale)
  elif status=='calendar':
   pic('prompt',100,274,44,44);pic(f'weekday_{(day.weekday()+1)%7}',135,276,76,40)
   for x,j in zip([209,227],f'{day.day:02d}'):pic('date_'+j,x,276,40,40)
   pic(f'month_{day.month-1}',265,276,76,40)
   if s%2==0:pic('cursor',319,274,44,44)
  elif status=='battery':
   pic('prompt',100,274,44,44);f=ImageFont.truetype(str(root/'res/font/terminal.ttf'),29*scale)
   ImageDraw.Draw(im).text((242*scale,296*scale),f'BATTERY {battery}%',font=f,fill='#63FFA7',anchor='mm')
 else:
  if globe=='hidden':pic('aod_art_noglobe',0,0,480,320)
  else:pic('aod_art',0,0,480,480)
 suffix='' if phosphor=='original' else '_'+phosphor
 for i,x in enumerate([32,118,258,344]):pic(('night_' if aod else 'digit_')+ds[i]+suffix,x,151,104,128)
 pic(('colon_night'+suffix) if aod else 'colon_active',220,170,40,90)
 return im
pr=root/'previews';pr.mkdir(exist_ok=True)
for aod,f in [(False,'active'),(True,'ambient')]:
 im=render(10,9,6,aod);im.save(pr/(f+'.png'));render(10,9,6,aod,scale=2).save(pr/(f+'-960.png'));im.resize((160,160),Image.Resampling.LANCZOS).save(pr/(f+'-160.png'))
 if not aod:render(13,14,34,day=datetime.date(2026,8,8),battery=79).save(root/'res/drawable-nodpi/preview.png')
stress=[(0,0),(8,58),(11,11),(12,0),(23,59),(10,9),(10,30),(13,59)];sheet=Image.new('RGB',(4*240,2*270),'#171717')
for i,(h,m) in enumerate(stress):
 im=render(h,m,i*7,False,True,datetime.date(2026,12,31),orbit=i*11);sheet.paste(im.resize((240,240),Image.Resampling.LANCZOS).convert('RGB'),(i%4*240,i//4*270));ImageDraw.Draw(sheet).text((i%4*240+12,i//4*270+245),f'{h:02d}:{m:02d} 24h',fill='white')
sheet.save(pr/'stress.png');render(23,59,59,False,False).save(pr/'12h-rollover.png');render(0,0,0,True).save(pr/'ambient-midnight.png')
# Proof of source motion samples, each paired with live time data.
sheet=Image.new('RGB',(6*160,2*180),'#111111')
for i in range(12):
 im=render(10,9,i*5,False,orbit=i*8);sheet.paste(im.resize((160,160),Image.Resampling.LANCZOS).convert('RGB'),(i%6*160,i//6*180));ImageDraw.Draw(sheet).text((i%6*160+8,i//6*180+162),f'frame {i*8}',fill='white')
sheet.save(pr/'motion.png')

# Native editor setting proofs (battery value here is an explicitly simulated fixture).
for key,opt in [('amber-battery',dict(phosphor='amber',motion='still',globe='still',status='battery')),('ice-minimal',dict(phosphor='ice',motion='still',globe='hidden',status='none'))]:
 for aod,mode in [(False,'active'),(True,'ambient')]:
  render(10,9,6,aod,**opt).save(pr/f'custom-{key}-{mode}.png')

# Preview examples simulate provider data; values are not device measurements.
render(10,9,6,metric={'type':'short','text':'18 °C','title':'Weather','icon':'cloud'}).save(pr/'metric-fixture-weather-active.png')
render(10,9,6,metric={'type':'range','text':'8200 steps','title':'Daily goal','value':8200,'min':0,'max':10000,'icon':'directions_walk'}).save(pr/'metric-fixture-steps-active.png')
render(10,9,6,metric={'type':'mono','icon':'favorite'}).save(pr/'metric-fixture-icon-active.png')
