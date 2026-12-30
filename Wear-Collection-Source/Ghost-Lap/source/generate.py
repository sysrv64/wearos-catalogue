from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
from batch_static_draws import batch_static_draws
import math, json, shutil, sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont
import palette as colors
P=Path(sys.argv[1]).resolve(); ghost=True
D=P/'res/drawable-nodpi'; D.mkdir(exist_ok=True)
S=P/'res/raw/watchface.xml'
def node(parent,tag,**attrs):return ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})
w=ET.Element('WatchFace',width='480',height='480')
node(w,'Metadata',key='CLOCK_TYPE',value='DIGITAL' if ghost else 'ANALOG')
node(w,'Metadata',key='PREVIEW_TIME',value='08:56:48' if ghost else '10:10:03')
config=node(w,'UserConfigurations')
if not ghost:
 c=node(config,'ColorConfiguration',id='palette',displayName='palette',defaultValue='dark')
 for name,colors in [('dark','#F4FAFF #BBD7EC #FFAA58'),('light','#223444 #435E71 #C35B11')]:
  node(c,'ColorOption',id=name,displayName=name,colors=colors)
sc=node(w,'Scene',backgroundColor='#000000')
def group(name,aod=False):
 g=node(sc,'Group',name=name,x=0,y=0,width=480,height=480,alpha=0 if aod else 255)
 node(g,'Localization',locales='en_US',calendar='GREGORIAN')
 node(g,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0)
 return g
active=group('Active');ambient=group('Ambient',True)
def draw(g):return node(g,'PartDraw',x=0,y=0,width=480,height=480)
def trans(el,t,v):node(el,'Transform',target=t,value=v)
def line(g,x1,y1,x2,y2,color,width=2,expr=None):
 e=node(draw(g),'Line',startX=x1,startY=y1,endX=x2,endY=y2);node(e,'Stroke',color=color,thickness=width,cap='ROUND')
 for k,v in (expr or {}).items():trans(e,k,v)
 return e
def circle(g,x,y,r,color,stroke=None,expr=None):
 e=node(draw(g),'Ellipse',x=x-r,y=y-r,width=2*r,height=2*r)
 node(e,'Stroke' if stroke else 'Fill',color=color,**({'thickness':stroke} if stroke else {}))
 for k,v in (expr or {}).items():trans(e,k,v)
 return e
def arc(g,r,start,end,color,width,expression=None):
 a=node(draw(g),'Arc',centerX=240,centerY=240,width=r*2,height=r*2,startAngle=start,endAngle=end)
 node(a,'Stroke',color=color,thickness=width,cap='ROUND')
 if expression:trans(a,'endAngle',expression)
 return a
def text(g,x,y,ww,h,size,color,fmt,params=(),family='q_lower'):
 p=node(g,'PartText',x=x,y=y,width=ww,height=h);t=node(p,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
 f=node(t,'Font',family=family,size=size,color=color);a=node(f,'Template');a.text=fmt if params else '%s'
 if not params:params=(json.dumps(fmt),)
 for e in params:node(a,'Parameter',expression=e)
 return p
def ref(g,name,expr):
 e=line(g,0,239,240,241,'#000000',1,{'startX':expr});node(e,'Reference',name=name,source='startX',defaultValue='0')
def image(g,name):
 p=node(g,'PartImage',x=0,y=0,width=480,height=480);node(p,'Image',resource=name)
def cond(g,name,expr):
 a=node(g,'Condition');z=node(a,'Expressions');node(z,'Expression',name=name).text=expr;return node(a,'Compare',expression=name)
def pt(r,a):return (240+r*math.sin(math.radians(a)),240-r*math.cos(math.radians(a)))
def ep(r,ex):
 return {'x':f'240+{r}*sin(rad({ex}))-6','y':f'240-{r}*cos(rad({ex}))-6'}
# Restore the source SVG mesh, original custom time digits and two runner poses.
import subprocess
if '--reuse-materials' not in sys.argv:subprocess.run(['node',str(P/'source/extract_layers.cjs'),str(D)],check=True)
for cid,default,opts in [('palette','lime',['lime','ember','mint']),('mode','race',['race','solo']),('goal','system',['system','goal5','goal75','goal10','goal15'])]:
 c=node(config,'ListConfiguration',id=cid,displayName=cid,defaultValue=default)
 for opt in opts:node(c,'ListOption',id=opt,displayName=opt)
goalexpr='([CONFIGURATION.goal] == "goal5" ? 5000 : [CONFIGURATION.goal] == "goal75" ? 7500 : [CONFIGURATION.goal] == "goal10" ? 10000 : [CONFIGURATION.goal] == "goal15" ? 15000 : clamp([STEP_GOAL],1,1000000))'
pace=f'round({goalexpr}*([HOUR_0_23]*60+[MINUTE])/1440)'
stepangle=f'5.7+348.6*clamp([STEP_COUNT]/{goalexpr},0,1)'
paceangle='5.7+348.6*([HOUR_0_23]*60+[MINUTE])/1440'
delta=f'([STEP_COUNT]-{pace})'
equal=f'([CONFIGURATION.mode] == "race" ? (1-clamp(abs({delta})/218,0,1)) : 0)'
hour='([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12])'
days='([DAY_OF_WEEK] == 1 ? "SUN" : [DAY_OF_WEEK] == 2 ? "MON" : [DAY_OF_WEEK] == 3 ? "TUE" : [DAY_OF_WEEK] == 4 ? "WED" : [DAY_OF_WEEK] == 5 ? "THU" : [DAY_OF_WEEK] == 6 ? "FRI" : "SAT")'
def img(g,res,x,y,w,h):
 p=node(g,'PartImage',x=x,y=y,width=w,height=h);node(p,'Image',resource=res);return p
for g,aod in [(active,False),(ambient,True)]:
 if not aod:img(g,'track_surface',0,0,480,480)
 for j,r,col,ang,startcol,endcol in [(0,222,'#D6FF36',stepangle,'#F2FE39','#B1FB38'),(1,196,'#64ADFF',paceangle,'#6ECCFF','#4F91FF')]:
  lane=cond(g,'pace_lane','[CONFIGURATION.mode] == "race"') if j else g
  if not aod:
   arc(lane,r,5.7,354.3,'#22291D' if j==0 else '#19222E',15)
   a=arc(lane,r,5.7,5.7,col,15,ang)
   node(a.find('Stroke'),'LinearGradient',startX=0,startY=0,endX=0,endY=480,colors=startcol+' '+endcol,positions='0 1')
   for k in range(1,100):
    big=k%5==0
    if j and not big:continue
    t=5.7+348.6*k/100;p,q=pt(r-(5 if big else 3.1),t),pt(r+(5 if big else 3.1),t)
    a=line(lane,*p,*q,'#314331',2.3 if big else 1.66)
    # native reactive contrasting ticks, suppressed within endpoint marker.
    color='#646C2A' if not j else '#395A8E';lit='#4A5920' if not j else '#2C5686'
    def cr(v):return 'colorRgb('+','.join(str(int(v[i:i+2],16)) for i in [1,3,5])+')'
    trans(a.find('Stroke'),'color',f'{ang} > {t:.3f} ? {cr(lit)} : {cr(color)}')
   rr=f'{r}'+(f'+1.95*{equal}' if j==0 else f'-6*{equal}')
   for f in range(2):
    b=cond(lane,f'runner_{j}_{f}',f'[SECOND]%2 == {f}')
    p=img(b,f'runner_{j}_{f}',220,220,40,40)
    trans(p,'x',f'220+({rr})*sin(rad({ang}))')
    trans(p,'y',f'220-({rr})*cos(rad({ang}))')
  else:
   arc(lane,r,5.7,5.7,'#798D2E' if j==0 else '#39639A',3.5,ang)
   circle(lane,240,240,6.4,col,None,{'x':f'240+{r}*sin(rad({ang}))-6.4','y':f'240-{r}*cos(rad({ang}))-6.4'})
 if not aod:
  race=cond(g,'race_readouts','[CONFIGURATION.mode] == "race"')
  img(race,'shoe_icon',163,92,32,32);img(race,'pace_icon',279,92,26,26)
  text(race,303,92,52,26,13,'#64ADFF','PACE')
  text(race,110,126,138,42,32,'#F8FBFF','%s',['numberFormat("#,##0",[STEP_COUNT])'])
  text(race,232,126,138,42,32,'#F8FBFF','%s',[f'numberFormat("#,##0",{pace})'])
  solo=cond(g,'solo_readouts','[CONFIGURATION.mode] == "solo"')
  img(solo,'shoe_icon',224,92,32,32)
  text(solo,155,126,170,42,32,'#F8FBFF','%s',['numberFormat("#,##0",[STEP_COUNT])'])
 else:
  img(g,'shoe_ambient',169,124,32,32)
  text(g,202,122,110,36,28,'#90AD68','%s',['numberFormat("#,##0",[STEP_COUNT])'])
 # Four custom SVG-derived digits; no static time bitmap.
 for index,(x,e) in enumerate([(77,f'floor({hour}/10)'),(154,f'{hour}%10'),(247,'floor([MINUTE]/10)'),(324,'[MINUTE]%10')]):
  for val in range(10):
   b=cond(g,f'digit{index}_{val}',f'{e} == {val}')
   img(b,f'digit_{"ambient" if aod else "active"}_{val}',x,204,71,72)
 for y in [226.4,253.6]:
  e=circle(g,237,y,6.4,'#717F8A' if aod else '#A9B0BA')
  if not aod:trans(e.find('Fill'),'color','[SECOND]%2 == 0 ? colorRgb(235,240,248) : colorRgb(140,149,159)')
 text(g,120,289,240,40,24,'#7C8998' if aod else '#D7DADE','%s %s',[days,'[DAY]'])
 if not aod:
  for name,cmp,col,bg,label in [('ahead','>','#D6FF36','#293320','AHEAD'),('behind','<','#64ADFF','#1E2B3C','BEHIND'),('level','==','#D6FF36','#293320','LEVEL')]:
   b=cond(g,name,f'[CONFIGURATION.mode] == "race" && {delta} {cmp} 0')
   e=node(draw(b),'RoundRectangle',x=154,y=341,width=172,height=44,cornerRadiusX=22,cornerRadiusY=22);node(e,'Fill',color=bg)
   text(b,155,343,170,40,21,col,label if name=='level' else '%s '+label,() if name=='level' else [f'numberFormat("#,##0",abs({delta}))'])
(P/'res/values/strings.xml').write_text('<resources><string name="app_name">Ghost Lap</string><string name="mode">Track mode</string><string name="race">Race the pace</string><string name="solo">Solo steps</string><string name="goal">Daily step goal</string><string name="system">Watch goal</string><string name="goal5">5,000 steps</string><string name="goal75">7,500 steps</string><string name="goal10">10,000 steps</string><string name="goal15">15,000 steps</string><string name="optional_data">Optional data</string><string name="palette">Palette</string><string name="lime">Lime / Ice</string><string name="ember">Ember / Sky</string><string name="mint">Mint / Violet</string></resources>')

# Three native list-selected palette branches, same live geometry and data.
import copy
ASSET_NAMES=colors.recolor_assets(D)
for original in [active,ambient]:
 sc.remove(original)
 for pname,m in colors.PALETTES.items():
  b=cond(sc,'palette_'+pname+'_'+original.get('name'),'[CONFIGURATION.palette] == '+json.dumps(pname))
  g=copy.deepcopy(original);g.set('name',original.get('name')+'_'+pname)
  for e in g.iter():
   for k,v in list(e.attrib.items()):
    if pname!='lime' and k=='resource' and v in ASSET_NAMES:v=v+'_'+pname
    else:
     for a,z in m.items():v=v.replace(a,z).replace(colors.cr(a),colors.cr(z))
    e.set(k,v)
  b.append(g)
# Native optional platform data slot; no default provider, no fabricated readings.
def data_slot(scene,x,y,width,height):
 slot=node(scene,'ComplicationSlot',slotId='1',displayName='optional_data',x=x,y=y,width=width,height=height,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
 node(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
 node(slot,'BoundingRoundBox',x=0,y=0,width=width,height=height,cornerRadius=height/2)
 node(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
 for typ in ['SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY']:
  c=node(slot,'Complication',type=typ)
  if typ=='EMPTY':continue
  bg=node(c,'PartDraw',x=0,y=0,width=width,height=height)
  b=node(bg,'RoundRectangle',x=2,y=0,width=width-4,height=height,cornerRadiusX=height/2,cornerRadiusY=height/2)
  node(b,'Fill',color='#D91C2630')
  if typ=='MONOCHROMATIC_IMAGE':
   q=node(c,'PartImage',x=(width-height)//2,y=3,width=height-6,height=height-6,tintColor='#F1F6FC')
   node(q,'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
   continue
  # Provider-supplied icon preferred; generic data icon is the empty-image fallback only.
  ib=cond(c,'has_provider_icon','textLength([COMPLICATION.MONOCHROMATIC_IMAGE]) > 0')
  q=node(ib,'PartImage',x=8,y=3,width=height-6,height=height-6,tintColor='#F1F6FC')
  node(q,'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
  fb=cond(c,'no_provider_icon','textLength([COMPLICATION.MONOCHROMATIC_IMAGE]) == 0')
  q=node(fb,'PartImage',x=8,y=3,width=height-6,height=height-6,tintColor='#F1F6FC')
  node(q,'Image',resource='monitoring')
  value='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else '(textLength([COMPLICATION.TEXT]) > 0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE]))'
  text(c,height+4,0,width-height-10,height,18,'#F1F6FC','%s',[value],family='SYNC_TO_DEVICE')

data_slot(sc,177,392,126,33)
normalize_tree(w);batch_static_draws(w);ET.indent(w);S.write_text(ET.tostring(w,encoding='unicode'))
# Compose the same SVG-derived layers, geometry and live-data inputs at 960px.
from PIL import ImageColor
import numpy as np
N=960;K=2
def render(h,m,s=0,steps=6248,goal=10000,aod=False,race=True,palette='lime',calendar_label='MON 28'):
 im=Image.new('RGBA',(N,N),(0,0,0,255))
 if not aod:im.alpha_composite(Image.open(D/'track_surface.png').convert('RGBA'))
 def color(c):return colors.mapped(c,palette)
 def tx(x,y,t,z,c):
  c=color(c)
  ImageDraw.Draw(im).text((x*K,y*K),t,font=ImageFont.truetype(str(P/'res/font/q_lower.ttf'),int(z*K)),fill=c,anchor='mm')
 def paste(n,x,y,w,h):
  if palette!='lime' and n in ASSET_NAMES:n=n+'_'+palette
  a=Image.open(D/(n+'.png')).convert('RGBA').resize((round(w*K),round(h*K)),Image.Resampling.LANCZOS);im.alpha_composite(a,(round(x*K),round(y*K)))
 def dot(x,y,r,c):
  c=color(c)
  ImageDraw.Draw(im).ellipse(((x-r)*K,(y-r)*K,(x+r)*K,(y+r)*K),fill=c)
 def arc2(r,start,end,c,wd):
  c=color(c)
  if end<=start:return
  rr=r+wd/2;box=tuple(z*K for z in (240-rr,240-rr,240+rr,240+rr))
  d=ImageDraw.Draw(im);d.arc(box,start-90,end-90,fill=c,width=round(wd*K));dot(*pt(r,start),wd/2,c);dot(*pt(r,end),wd/2,c)
 def grad_arc(r,start,end,top,bottom,wd):
  top,bottom=color(top),color(bottom)
  if end<=start:return
  mask=Image.new('L',(N,N));d=ImageDraw.Draw(mask);rr=r+wd/2;box=tuple(z*K for z in (240-rr,240-rr,240+rr,240+rr))
  d.arc(box,start-90,end-90,fill=255,width=round(wd*K))
  # Arc draw implementation centers stroke inside box; compensate radius using shifted bounding box.
  # Gradient is vertical, as in source SVG/WFF.
  for a in [start,end]:
   x,y=pt(r,a);d.ellipse(((x-wd/2)*K,(y-wd/2)*K,(x+wd/2)*K,(y+wd/2)*K),fill=255)
  t=np.linspace(0,1,N)[:,None];colors=np.asarray(ImageColor.getrgb(top))*(1-t)+np.asarray(ImageColor.getrgb(bottom))*t
  arr=np.broadcast_to(colors[:,None,:],(N,N,3)).astype('uint8');a=Image.fromarray(arr).convert('RGBA');a.putalpha(mask);im.alpha_composite(a)
 pv=round(goal*(h*60+m)/1440);de=steps-pv;eq=1-min(1,abs(de)/218) if race else 0
 for j,r,col,f,top,bottom in [(0,222,'#D6FF36',min(1,steps/goal),'#F2FE39','#B1FB38'),(1,196,'#64ADFF',(h*60+m)/1440,'#6ECCFF','#4F91FF')]:
  if j and not race:continue
  ang=5.7+348.6*f
  if not aod:
   arc2(r,5.7,354.3,'#22291D' if not j else '#19222E',15);grad_arc(r,5.7,ang,top,bottom,15)
   d=ImageDraw.Draw(im)
   for k in range(1,100):
    big=k%5==0
    if j and not big:continue
    t=5.7+348.6*k/100
    a,b=pt(r-(5 if big else 3.1),t),pt(r+(5 if big else 3.1),t)
    c=('#4A5920' if t<ang else '#646C2A') if not j else ('#2C5686' if t<ang else '#395A8E')
    d.line([tuple(z*K for z in a),tuple(z*K for z in b)],fill=color(c),width=round((2.3 if big else 1.66)*K))
   x,y=pt(r+(1.95*eq if not j else -6*eq),ang);paste(f'runner_{j}_{s%2}',x-20,y-20,40,40)
  else:
   arc2(r,5.7,ang,'#798D2E' if not j else '#39639A',3.5);dot(*pt(r,ang),6.4,col)
 if not aod and race:
  paste('shoe_icon',163,92,32,32);paste('pace_icon',279,92,26,26);tx(329,105,'PACE',13,'#64ADFF')
  tx(179,147,f'{steps:,}',32,'#F8FBFF');tx(301,147,f'{pv:,}',32,'#F8FBFF')
 elif not aod:
  paste('shoe_icon',224,92,32,32);tx(240,147,f'{steps:,}',32,'#F8FBFF')
 else:
  paste('shoe_ambient',169,124,32,32);tx(257,140,f'{steps:,}',28,'#90AD68')
 for x,n in zip([77,154,247,324],f'{h:02}{m:02}'):paste(f'digit_{"ambient" if aod else "active"}_{n}',x,204,71,72)
 for y in [226.4,253.6]:dot(237,y,6.4,'#717F8A' if aod else '#EBF0F8' if s%2==0 else '#8C959F')
 tx(240,309,calendar_label,24,'#7C8998' if aod else '#D7DADE')
 if not aod and race:
  d=ImageDraw.Draw(im);d.rounded_rectangle((154*K,341*K,326*K,385*K),22*K,fill=color('#293320' if de>=0 else '#1E2B3C'));tx(240,363,'LEVEL' if de==0 else f'{abs(de):,} '+('AHEAD' if de>0 else 'BEHIND'),21,'#D6FF36' if de>=0 else '#64ADFF')
 return im.convert('RGB')
for name,h,m,s,steps,aod in [('active',10,8,0,6248,False),('ambient',10,8,0,6248,True),('midnight',0,0,0,0,False),('stress',23,59,59,12500,False),('crossing',3,15,0,1000,False)]:
 im=render(h,m,s,steps=steps,aod=aod);im.save(P/'previews'/f'{name}-960.png');im.resize((480,480),Image.Resampling.LANCZOS).save(P/'previews'/f'{name}.png')
 if name=='active':render(8,56,48,steps=7268,calendar_label='THU 12').resize((480,480),Image.Resampling.LANCZOS).save(D/'preview.png')

for name,goal,race,aod in [('solo',10000,False,False),('goal-7500',7500,True,False),('solo-aod',10000,False,True)]:
 im=render(10,8,0,goal=goal,race=race,aod=aod);im.save(P/'previews'/f'{name}-960.png');im.resize((480,480),Image.Resampling.LANCZOS).save(P/'previews'/f'{name}.png')

# Host-only fixture proof (simulated provider supplied text/icon). Never included as actual sensor data.
from PIL import ImageFont
fixture=Image.open(P/'previews'/'active-960.png').convert('RGB')
d=ImageDraw.Draw(fixture)
x,y,ww,hh=177,392,126,33

d.rounded_rectangle(((x+2)*2,y*2,(x+ww-2)*2,(y+hh)*2),radius=hh,fill='#1C2630')
# Battery icon fixture chosen only to illustrate a provider-supplied symbol and text.
ix=(x+hh//2)*2;iy=(y+hh//2)*2
d.rounded_rectangle((ix-13,iy-8,ix+10,iy+8),radius=3,outline='#F1F6FC',width=2);d.rectangle((ix+10,iy-4,ix+14,iy+4),fill='#F1F6FC');d.rectangle((ix-10,iy-5,ix+5,iy+5),fill='#F1F6FC')
d.text(((x+hh+ww//2)//1*2-28,iy),'72%',font=ImageFont.truetype(str(P/'res/font/q_lower.ttf'),36),fill='#F1F6FC',anchor='mm')
fixture.save(P/'previews'/'provider-fixture-960.png');fixture.resize((480,480),Image.Resampling.LANCZOS).save(P/'previews'/'provider-fixture.png')

for name in ['ember','mint']:
 im=render(10,8,palette=name);im.save(P/'previews'/f'palette-{name}-960.png');im.resize((480,480),Image.Resampling.LANCZOS).save(P/'previews'/f'palette-{name}.png')
