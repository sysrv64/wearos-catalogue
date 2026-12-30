from PIL import Image,ImageDraw,ImageFont
from metric_preview import fixture
from pathlib import Path
import datetime,json
root=Path(__file__).resolve().parent.parent
def render(h,m,aod=False,target=30,mode24=True,day=datetime.date(2026,12,27),scale=1,paper="ivory",pigment="red",timer="full",calendar="show",primary_metric=None,secondary_metric=None):
 d=root/'res/drawable-nodpi';im=Image.new('RGBA',(480*scale,480*scale),'black')
 def pic(n,x,y,w,h,angle=0):
  a=Image.open(d/(n+'.png')).convert('RGBA').resize((w*scale,h*scale),Image.Resampling.LANCZOS)
  if angle:a=a.rotate(-angle,resample=Image.Resampling.BICUBIC,expand=False)
  im.alpha_composite(a,(round(x*scale),round(y*scale)))
 def dot(x,y,r,c):ImageDraw.Draw(im).ellipse(((x-r)*scale,(y-r)*scale,(x+r)*scale,(y+r)*scale),fill=c)
 def txt(t,x,y,size,color):
  f=ImageFont.truetype(str(root/'res/font/inter.ttf'),size*scale);ImageDraw.Draw(im).text((x*scale,y*scale),t,font=f,fill=color,anchor='mm')
 suffix='' if pigment=='red' else '_'+pigment
 if not aod:pic('paper'+('' if paper=='ivory' else '_'+paper),0,0,480,480)
 left=(target-m+60)%60;bb=json.loads((root/'source/fold_bounds.json').read_text())
 for i in range(60):
  if timer!='off' and (i-m+60)%60<left:
   x,y,X,Y=bb[i+(60 if aod else 0)];pic(('tick_' if aod else 'fold_')+f'{i:02}'+suffix,x,y,X-x,Y-y)
 pair='pair_night' if aod else 'pair';pic(pair+'_'+str(h if mode24 else h%12 or 12),79,180,144,120);pic(pair+'_'+str(m),257,180,144,120)
 ink='#D5D1C2' if aod else '#191815';dot(240,222,4.8 if aod else 5.5,ink);dot(240,258,4.8 if aod else 5.5,ink)
 date='date_night' if aod else 'date'
 if primary_metric is not None:fixture(im,(135,96,210,56),primary_metric,scale,'#A8A29A' if aod else '#191815','#443E32' if aod else '#C8BFAE')
 elif calendar=='show':pic(date+'_week_'+str((day.weekday()+1)%7),182,106,60,36);dot(253,124,2.3,'#9B968D' if aod else '#191815');pic(date+'_day_'+str(day.day),264,106,36,36)
 if timer=='full':pic(('bell_night' if aod else 'bell_active')+suffix,175,336,32,32);pic(('left_night' if aod else 'left')+'_'+str(left),210,334,100,36);txt(f'TO :{target:02d}',240,378,16,'#A8A29A' if aod else '#6C5144')
 pic('marker_night' if aod else 'marker_active',0,0,480,480,m*6)
 if timer!='off':pic('deadline_marker'+suffix,0,0,480,480,target*6)
 if secondary_metric is not None:fixture(im,(160,300,160,28),secondary_metric,scale,'#A8A29A' if aod else '#8E3820','#403126' if aod else '#D9B9A9')
 return im
pr=root/'previews';pr.mkdir(exist_ok=True)
for aod,f in [(False,'active'),(True,'ambient')]:
 im=render(10,8,aod,timer="off");im.save(pr/(f+'.png'));render(10,8,aod,scale=2,timer="off").save(pr/(f+'-960.png'));im.resize((160,160),Image.Resampling.LANCZOS).save(pr/(f+'-160.png'))
 if not aod:render(9,48,day=datetime.date(2026,10,5),timer='off').save(root/'res/drawable-nodpi/preview.png')
stress=[(0,0),(8,58),(11,11),(12,0),(23,59),(10,9),(10,30),(13,59)];sheet=Image.new('RGB',(4*240,2*270),'#171717')
for i,(h,m) in enumerate(stress):
 im=render(h,m,False,30,True,datetime.date(2026,12,31));sheet.paste(im.resize((240,240),Image.Resampling.LANCZOS).convert('RGB'),(i%4*240,i//4*270));ImageDraw.Draw(sheet).text((i%4*240+12,i//4*270+245),f'{h:02d}:{m:02d} 24h',fill='white')
sheet.save(pr/'stress.png');render(23,59,False,0,False).save(pr/'12h-rollover.png');render(0,0,True,0).save(pr/'ambient-midnight.png')

for key,opt in [('cool-cobalt',dict(paper='cool',pigment='blue',timer='full',target=45)),('warm-jade-rim',dict(paper='warm',pigment='green',timer='rim',target=15,calendar='hide')),('clock-only',dict(timer='off',calendar='hide'))]:
 for aod,mode in [(False,'active'),(True,'ambient')]:
  render(10,8,aod,**opt).save(pr/f'custom-{key}-{mode}.png')

# Preview examples are explicitly simulated data provider fixtures.
for aod,mode in [(False,'active'),(True,'ambient')]:
 render(10,8,aod,primary_metric={'type':'short','text':'72 bpm','title':'Heart rate','icon':'favorite'},secondary_metric={'type':'range','text':'76%','value':76,'min':0,'max':100,'icon':'battery_full'}).save(pr/f'metric-fixture-heart-battery-{mode}.png')
 render(10,8,aod,primary_metric={'type':'short','text':'18 °C','title':'Weather','icon':'cloud'},secondary_metric={'type':'mono','icon':'directions_walk'}).save(pr/f'metric-fixture-weather-{mode}.png')
