from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
def fixture(im,slot,metric,scale,active='#63FFA7',bg='#16422C'):
 x,y,w,h=slot;d=ImageDraw.Draw(im)
 # Device UI font approximated with a Unicode proof font, not a claimed runtime capture.
 font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
 def txt(t,cx,cy,size):
  f=ImageFont.truetype(font,round(size*scale))
  d.text((cx*scale,cy*scale),str(t),font=f,fill=active,anchor='mm')
 ico=Image.open(ROOT/'source/material-symbols'/f'{metric["icon"]}.png').convert('RGBA')
 mask=ico.getchannel('A');ic=Image.new('RGBA',ico.size,active);ic.putalpha(mask)
 size=(min(w,h)-4) if metric['type']=='mono' else min(26,h-4)
 ic=ic.resize((size*scale,size*scale),Image.Resampling.LANCZOS)
 ix=x+(w-size)//2 if metric['type']=='mono' else x+5;iy=y+(h-size)//2
 im.alpha_composite(ic,(ix*scale,iy*scale))
 if metric['type']=='mono':return
 tx=35 if h>=36 else 27;tw=w-tx-4;cx=x+tx+tw/2
 if metric['type']=='short':
  if h>=44:
   txt(metric['text'],cx,y+h*0.315,min(28,h//2));txt(metric.get('title',''),cx,y+h*.79,min(15,h//3))
  else:txt(metric['text'],cx,y+h/2,min(20,h-6))
 else:
  val=metric['value'];num=f'{val:.2f}'.rstrip('0').rstrip('.') if isinstance(val,float) else str(val)
  if h>=44:
   txt(metric.get('text') or num,cx,y+h*.24,min(24,h//2));txt(metric.get('title',''),cx,y+int(h*.47)+9,14)
   sy=y+h-6;bh=4
  else:txt(metric.get('text') or num,cx,y+(h-6)/2,min(19,h-8));sy=y+h-4;bh=3
  ratio=min(1,max(0,(val-metric['min'])/max(.0001,metric['max']-metric['min'])))
  d.rectangle(((x+tx)*scale,sy*scale,(x+tx+tw)*scale,(sy+bh)*scale),fill=bg)
  d.rectangle(((x+tx)*scale,sy*scale,(x+tx+tw*ratio)*scale,(sy+bh)*scale),fill=active)
