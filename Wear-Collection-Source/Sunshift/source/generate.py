from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
from batch_static_draws import batch_static_draws
import math, json, shutil, sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont
import materials
P=Path(sys.argv[1]).resolve(); ghost='ghost' in P.name.lower()
D=P/'res/drawable-nodpi'; D.mkdir(exist_ok=True)
S=P/'res/raw/watchface.xml'
def node(parent,tag,**attrs):return ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})
w=ET.Element('WatchFace',width='480',height='480')
node(w,'Metadata',key='CLOCK_TYPE',value='DIGITAL' if ghost else 'ANALOG')
node(w,'Metadata',key='PREVIEW_TIME',value='10:08:00' if ghost else '09:52:06')
config=node(w,'UserConfigurations')
if not ghost:
 c=node(config,'ListConfiguration',id='palette',displayName='palette',defaultValue='dark')
 for name,colors in [('dark','#F4FAFF #BBD7EC #FFA754'),('light','#223444 #435E71 #A1430E'),('graphite','#EEF7FF #BDCCD6 #FFA754'),('sandstone','#223444 #594D3E #A1430E')]:
  node(c,'ListOption',id=name,displayName=name)
orient=node(config,'ListConfiguration',id='orientation',displayName='orientation',defaultValue='south')
node(orient,'ListOption',id='south',displayName='south')
node(orient,'ListOption',id='north',displayName='north')
for cid,d,opts in [('seconds','seconds_on',['seconds_on','seconds_off']),('solar_readouts','readouts_on',['readouts_on','readouts_off'])]:
 c=node(config,'ListConfiguration',id=cid,displayName=cid,defaultValue=d)
 for opt in opts:node(c,'ListOption',id=opt,displayName=opt)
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
pace='round([STEP_GOAL]*([HOUR_0_23]*60+[MINUTE])/1440)'
stepangle='7+346*clamp([STEP_COUNT]/[STEP_GOAL],0,1)'
paceangle='7+346*([HOUR_0_23]*60+[MINUTE])/1440'
if ghost:
 for g,aod in [(active,False),(ambient,True)]:
  if not aod:
   circle(g,240,240,234,'#14191F');circle(g,240,240,174,'#101419')
  for r,col,ex in [(222,'#D8FF32',stepangle),(194,'#52B8FF',paceangle)]:
   arc(g,r,7,353,'#252D37' if not aod else '#161E24',16 if not aod else 2)
   arc(g,r,7,7,col,16 if not aod else 3,ex)
   circle(g,240,240,6,col,None,ep(r,ex))
   if not aod:
    for a in range(12,353,12):
     p,q=pt(r-4,a),pt(r+4,a);line(g,*p,*q,'#4C5966',1)
  for i in range(4):
   for j in range(3):
    if (i+j)%2==0:
     e=node(draw(g),'Rectangle',x=232+j*5,y=9+i*5,width=5,height=5);node(e,'Fill',color='#F4F7FA')
  text(g,78,98,156,32,20,'#D8FF32','TODAY');text(g,246,98,156,32,20,'#52B8FF','PACE')
  text(g,72,126,168,45,35,'#EEF6FF','%s',['numberFormat("#,##0",[STEP_COUNT])'])
  text(g,240,126,168,45,35,'#EEF6FF','%s',[f'numberFormat("#,##0",{pace})'])
  text(g,60,186,360,105,96,'#F3F6FC','%s:%s',['([IS_24_HOUR_MODE] ? [HOUR_0_23_Z] : [HOUR_1_12_Z])','[MINUTE_Z]'],family='q_clock')
  text(g,120,288,240,37,24,'#C9D0D8','%s %s',['[DAY_OF_WEEK_S]','[DAY]'])
  if not aod:
   e=node(draw(g),'RoundRectangle',x=144,y=344,width=192,height=44,cornerRadiusX=22,cornerRadiusY=22);node(e,'Fill',color='#252F22')
  for name,ex,col,label in [('ahead',f'[STEP_COUNT] >= {pace}','#D8FF32','AHEAD'),('behind',f'[STEP_COUNT] < {pace}','#52B8FF','BEHIND')]:
   branch=cond(g,name,ex);text(branch,142,345,196,40,22,col,'%s '+label,[f'numberFormat("#,##0",abs([STEP_COUNT]-{pace}))'])
else:
 # Almaty fixed location, local clock assumption; NOAA fractional-year approximation.
 # ecliptic declination and EoT from standard harmonics, in degrees/minutes.
 gamma='rad(360*([DAY_OF_YEAR]-1+([HOUR_0_23]*60+[MINUTE]-720)/1440)/365)'
 decl=f'deg(0.006918-0.399912*cos({gamma})+0.070257*sin({gamma})-0.006758*cos(2*{gamma})+0.000907*sin(2*{gamma})-0.002697*cos(3*{gamma})+0.00148*sin(3*{gamma}))'
 eq=f'229.18*(0.000075+0.001868*cos({gamma})-0.032077*sin({gamma})-0.014615*cos(2*{gamma})-0.040849*sin(2*{gamma}))'
 # references defined in scene before active groups, invisible black line
 sc.remove(active);sc.remove(ambient)
 solar=node(sc,'Group',name='AlmatySolarModel',x=0,y=0,width=480,height=480)
 node(solar,'Localization',timeZone='Asia/Almaty',calendar='GREGORIAN')
 ref(solar,'decl',decl);ref(solar,'eq',eq)
 ref(solar,'ha','([HOUR_0_23]*60+[MINUTE]+[REFERENCE.eq]+7.56-720)/4')
 ref(solar,'elev','deg(asin(clamp(sin(rad(43.24))*sin(rad([REFERENCE.decl]))+cos(rad(43.24))*cos(rad([REFERENCE.decl]))*cos(rad([REFERENCE.ha])),-1,1)))')
 ref(solar,'azbase','deg(acos(clamp((sin(rad([REFERENCE.decl]))-sin(rad([REFERENCE.elev]))*sin(rad(43.24)))/(cos(rad([REFERENCE.elev]))*cos(rad(43.24))),-1,1)))')
 ref(solar,'az','[REFERENCE.ha] < 0 ? [REFERENCE.azbase] : 360-[REFERENCE.azbase]')
 ref(solar,'set','round(720-7.56-[REFERENCE.eq]+4*deg(acos(clamp((sin(rad(-0.833))-sin(rad(43.24))*sin(rad([REFERENCE.decl])))/(cos(rad(43.24))*cos(rad([REFERENCE.decl]))),-1,1))))')
 ref(solar,'displayaz','([REFERENCE.az]+([CONFIGURATION.orientation] == "south" ? 180 : 0))%360')
 ref(solar,'shadow','clamp(8/(tan(rad(clamp([REFERENCE.elev],3,89)))),3,28)')
 sc.append(active);sc.append(ambient)
 for g,aod in [(active,False),(ambient,True)]:
  col='#879AAD' if aod else '[CONFIGURATION.palette.0]'
  muted='#485564' if aod else '[CONFIGURATION.palette.1]'
  accent='#B36033' if aod else '[CONFIGURATION.palette.2]'
  if not aod:
   for n in ['dark','light','graphite','sandstone']:
    for day in [True,False]:
     branch=cond(g,n+('day' if day else 'night'),f'[CONFIGURATION.palette] == "{n}" && '+('[REFERENCE.elev] > 0' if day else '[REFERENCE.elev] <= 0'))
     z=node(branch,'PartImage',x=0,y=0,width=480,height=480)
     node(z,'Image',resource=f'dial_{n}_{"day" if day else "night"}')
     if day:trans(z,'angle','[REFERENCE.displayaz]')
   n=text(g,208,30,64,23,15,muted,'N');trans(n,'y','[CONFIGURATION.orientation] == "south" ? 434 : 30')
  for a in range(0,360,30):
   p,q=pt(218,a),pt(228,a);line(g,*p,*q,muted,3 if not aod else 2)
  hr='([HOUR_0_11]*30+[MINUTE]*0.5)';mn='([MINUTE]*6)' if aod else '([MINUTE]*6+[SECOND]*0.1)'
  hr='([HOUR_0_11]*30+[MINUTE]*0.5)';mn='([MINUTE]*6)' if aod else '([MINUTE]*6+[SECOND]*0.1)'
  # The source's hour baton floats at 127..193; the minute baton spans 28..197.
  # Separate rotated SDF shadows precede both live hands for authentic layer depth.
  for hand,ang,height in [('hour',hr,6.3),('minute',mn,8.1)]:
   if not aod:
    for variant,islight in [('dark',False),('light',True)]:
     expr='([CONFIGURATION.palette] == "light" || [CONFIGURATION.palette] == "sandstone")'
     b=cond(g,hand+'shadow'+variant,('[REFERENCE.elev] > 0 && '+(expr if islight else '!'+expr)))
     q=node(b,'PartImage',x=0,y=0,width=480,height=480);node(q,'Image',resource=f'{hand}_shadow_{variant}')
     trans(q,'angle',ang)
     projection=f'clamp({height}/tan(rad(clamp([REFERENCE.elev],3,89))),0,32)'
     trans(q,'x',f'-{projection}*sin(rad([REFERENCE.displayaz]))')
     trans(q,'y',f'{projection}*cos(rad([REFERENCE.displayaz]))')
  for center,x in [(270,94),(90,280)]:
   shift=f'abs({hr}-{center}) < 22 || abs({mn}-{center}) < 22'
   labelgroup=cond(g,'solar_altitude','[CONFIGURATION.solar_readouts] == "readouts_on"') if center==270 else g
   if center==270:
    p=node(labelgroup,'PartImage',x=124,y=199,width=42,height=36,tintColor=accent);node(p,'Image',resource='sun_elevation');trans(p,'y',f'({shift}) ? 135 : 199')
   else:
    q=text(g,x,207,108,22,17,accent,'%s',('([DAY_OF_WEEK] == 1 ? "SUN" : [DAY_OF_WEEK] == 2 ? "MON" : [DAY_OF_WEEK] == 3 ? "TUE" : [DAY_OF_WEEK] == 4 ? "WED" : [DAY_OF_WEEK] == 5 ? "THU" : [DAY_OF_WEEK] == 6 ? "FRI" : "SAT")',));trans(q,'y',f'({shift}) ? 143 : 207')
   q=text(labelgroup,x,229,108,37,30,col,'%s°' if center==270 else '%s',('round([REFERENCE.elev])',) if center==270 else ('[DAY]',))
   trans(q,'y',f'({shift}) ? 165 : 229')
  sunsetgroup=cond(g,'solar_sunset','[CONFIGURATION.solar_readouts] == "readouts_on"')
  p=node(sunsetgroup,'PartImage',x=219,y=304,width=42,height=34,tintColor=accent);node(p,'Image',resource='sunset_icon')
  text(sunsetgroup,155,331,170,35,26,col,'%s:%s',['numberFormat("00",floor([REFERENCE.set]/60))','numberFormat("00",[REFERENCE.set]%60)'])
  for hand,ang in [('hour',hr),('minute',mn)]:
   if aod:
    q=node(g,'PartImage',x=0,y=0,width=480,height=480);node(q,'Image',resource=hand+'_ambient');trans(q,'angle',ang)
   else:
    for variant,islight in [('dark',False),('light',True)]:
     expr='([CONFIGURATION.palette] == "light" || [CONFIGURATION.palette] == "sandstone")'
     b=cond(g,hand+variant,expr if islight else '!'+expr)
     q=node(b,'PartImage',x=0,y=0,width=480,height=480);node(q,'Image',resource=f'{hand}_{variant}');trans(q,'angle',ang)
  if not aod:
   secgroup=cond(g,'seconds_visible','[CONFIGURATION.seconds] == "seconds_on"')
   sa='[SECOND]*6';line(secgroup,240,240,240,241,'#FF601D',3,{'startX':f'240-37*sin(rad({sa}))','startY':f'240+37*cos(rad({sa}))','endX':f'240+208*sin(rad({sa}))','endY':f'240-208*cos(rad({sa}))'})
   line(secgroup,240,240,240,241,'#FF601D',9.9,{'startX':f'240-53*sin(rad({sa}))','startY':f'240+53*cos(rad({sa}))','endX':f'240-20*sin(rad({sa}))','endY':f'240+20*cos(rad({sa}))'})
  if aod:circle(g,240,240,8,accent,2)
  else:circle(g,240,240,12.5,col);circle(g,240,240,8.7,'#151C26');circle(g,240,240,4.6,'#FF601D')
# A ListConfiguration selects palette IDs. Give each active branch literal colors,
# rather than comparing a ColorConfiguration (whose value is a color) to a string.
import copy
sc.remove(active)
for pname,colors in [('dark',['#F4FAFF','#BBD7EC','#FFA754']),('light',['#223444','#435E71','#A1430E']),('graphite',['#EEF7FF','#BDCCD6','#FFA754']),('sandstone',['#223444','#594D3E','#A1430E'])]:
 branch=cond(sc,'palette_'+pname,f'[CONFIGURATION.palette] == "{pname}"')
 ag=copy.deepcopy(active);ag.set('name','Active_'+pname)
 for e in ag.iter():
  for k,v in list(e.attrib.items()):
   for i,c in enumerate(colors):v=v.replace(f'[CONFIGURATION.palette.{i}]',c)
   e.set(k,v)
 branch.append(ag)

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

data_slot(sc,184,4,112,26)
normalize_tree(w);batch_static_draws(w);ET.indent(w);S.write_text(ET.tostring(w,encoding='unicode'))
if ghost:
 config.clear();w.remove(config);normalize_tree(w);batch_static_draws(w);ET.indent(w);S.write_text(ET.tostring(w,encoding='unicode'))
else:
 (P/'res/values/strings.xml').write_text('<resources><string name="app_name">Sunshift</string><string name="palette">Palette</string><string name="dark">Midnight blue</string><string name="light">Ice</string><string name="graphite">Graphite</string><string name="sandstone">Sandstone</string><string name="orientation">Dial orientation</string><string name="south">North at bottom</string><string name="north">North at top</string><string name="seconds">Seconds hand</string><string name="seconds_on">Show seconds</string><string name="seconds_off">Hide seconds</string><string name="solar_readouts">Solar readouts</string><string name="readouts_on">Show altitude and sunset</string><string name="readouts_off">Hide altitude and sunset</string><string name="optional_data">Optional data</string></resources>')
# Re-render the exact WFF layers at 960px, and picker proofs at 480px.
if '--reuse-materials' not in sys.argv:
 materials.generate(D)
 materials.icons(D)
from PIL import ImageOps
N=960; K=N/480
def render(h,m,s=0,day=362,aod=False,palette='dark',solar_h=None,solar_m=None,orientation='south',seconds=True,readouts=True,solar_city=None,calendar_label=('MON','28')):
 el,az,sunset=materials.solar(h if solar_h is None else solar_h,m if solar_m is None else solar_m,day)
 az=(az+(180 if orientation=='south' else 0))%360
 im=Image.new('RGBA',(N,N),(0,0,0,255))
 if not aod:
  bg=Image.open(D/f'dial_{palette}_{"day" if el>0 else "night"}.png').convert('RGBA')
  if el>0:bg=bg.rotate(-az,resample=Image.Resampling.BICUBIC)
  im.alpha_composite(bg)
 d=ImageDraw.Draw(im)
 def px(p):return tuple(z*K for z in p)
 def circ(x,y,r,c):d.ellipse((int((x-r)*K),int((y-r)*K),int((x+r)*K),int((y+r)*K)),fill=c)
 def ln(a,b,c,z):
  d.line([px(a),px(b)],fill=c,width=max(1,round(z*K)));circ(*a,z/2,c);circ(*b,z/2,c)
 def tx(x,y,t,z,c):
  d.text(px((x,y)),t,font=ImageFont.truetype(str(P/'res/font/q_lower.ttf'),int(z*K)),fill=c,anchor='mm')
 def icon(name,x,y,w,h,color):
  from PIL import ImageColor
  a=Image.open(D/(name+'.png')).convert('RGBA').resize((int(w*K),int(h*K)),Image.Resampling.LANCZOS); c=Image.new('RGBA',a.size,ImageColor.getrgb(color)+(255,));c.putalpha(a.getchannel('A'));im.alpha_composite(c,(round(x*K),round(y*K)))
 light=palette in ('light','sandstone')
 c='#879AAD' if aod else '#223444' if light else '#F4FAFF';mu='#485564' if aod else '#435E71' if light else '#BBD7EC';ac='#B36033' if aod else '#A1430E' if light else '#FFA754'
 if not aod:tx(240,446 if orientation=='south' else 42,'N',15,mu)
 for a in range(0,360,30):ln(pt(218,a),pt(228,a),mu,2)
 ha=(h%12)*30+m*.5;ma=m*6+(0 if aod else s*.1)
 variant='light' if light else 'dark'
 def layer(name,ang,dx=0,dy=0):
  a=Image.open(D/(name+'.png')).convert('RGBA').rotate(-ang,resample=Image.Resampling.BICUBIC)
  im.alpha_composite(a,(round(dx*K),round(dy*K)))
 for name,ang,height in [('hour',ha,6.3),('minute',ma,8.1)]:
  if not aod and el>0:
   sh=min(32,height/math.tan(math.radians(max(3,min(89,el)))))
   layer(name+'_shadow_'+variant,ang,-sh*math.sin(math.radians(az)),sh*math.cos(math.radians(az)))
 for center,x,label,value in [(270,148,'SUN',f'{round(el)}°'),(90,334,*calendar_label)]:
  if center==270 and not readouts:continue
  shift=64 if abs(ha-center)<22 or abs(ma-center)<22 else 0
  if center==270:icon('sun_elevation',124,199-shift,42,36,ac)
  else:tx(x,218-shift,label,17,ac)
  tx(x,247-shift,value,30,c)
 if readouts:
  icon('sunset_icon',219,304,42,34,ac)
  label=f'{sunset//60:02}:{sunset%60:02}'
  if solar_city:label=f'{solar_city} {label}'
  tx(240,349,label,21 if solar_city else 26,c)
 for name,ang in [('hour',ha),('minute',ma)]:layer(name+('_ambient' if aod else '_'+variant),ang)
 if not aod:
  if seconds:ln(pt(-37,s*6),pt(208,s*6),'#FF601D',3);ln(pt(-53,s*6),pt(-20,s*6),'#FF601D',9.9)
  circ(240,240,12.5,c);circ(240,240,8.7,'#151C26');circ(240,240,4.6,'#FF601D')
 else:
  d.ellipse((232*K,232*K,248*K,248*K),outline=ac,width=4)
 return im.convert('RGB')
for name,h,m,s,aod,pal,sh in [('active',10,10,3,False,'dark',None),('ambient',10,10,0,True,'dark',None),('midnight',0,0,0,False,'dark',None),('stress',23,59,59,False,'dark',None),('crossing',3,15,0,False,'dark',None),('light',10,10,3,False,'light',None),('graphite',10,10,3,False,'graphite',None),('sandstone',10,10,3,False,'sandstone',None),('other_timezone',14,10,3,False,'dark',10)]:
 im=render(h,m,s,aod=aod,palette=pal,solar_h=sh)
 im.save(P/'previews'/f'{name}-960.png')
 im.resize((480,480),Image.Resampling.LANCZOS).save(P/'previews'/f'{name}.png')
 if name=='active':
  # The picker models automatic location in the original reference city;
  # the runtime labels whichever city is actually selected.
  render(9,52,6,day=10,aod=aod,palette=pal,solar_city='ALA',calendar_label=('SAT','10')).resize((480,480),Image.Resampling.LANCZOS).save(D/'preview.png')

for name,opts in [('north-top',{'orientation':'north'}),('no-seconds',{'seconds':False}),('minimal-readouts',{'readouts':False}),('minimal-aod',{'readouts':False,'aod':True})]:
 im=render(10,10,3,**opts);im.save(P/'previews'/f'{name}-960.png');im.resize((480,480),Image.Resampling.LANCZOS).save(P/'previews'/f'{name}.png')

# Host-only fixture proof (simulated provider supplied text/icon). Never included as actual sensor data.
from PIL import ImageFont
fixture=Image.open(P/'previews'/'active-960.png').convert('RGB')
d=ImageDraw.Draw(fixture)
x,y,ww,hh=184,4,112,26

d.rounded_rectangle(((x+2)*2,y*2,(x+ww-2)*2,(y+hh)*2),radius=hh,fill='#1C2630')
# Battery icon fixture chosen only to illustrate a provider-supplied symbol and text.
ix=(x+hh//2)*2;iy=(y+hh//2)*2
d.rounded_rectangle((ix-13,iy-8,ix+10,iy+8),radius=3,outline='#F1F6FC',width=2);d.rectangle((ix+10,iy-4,ix+14,iy+4),fill='#F1F6FC');d.rectangle((ix-10,iy-5,ix+5,iy+5),fill='#F1F6FC')
d.text(((x+hh+ww//2)//1*2-28,iy),'72%',font=ImageFont.truetype(str(P/'res/font/q_lower.ttf'),36),fill='#F1F6FC',anchor='mm')
fixture.save(P/'previews'/'provider-fixture-960.png');fixture.resize((480,480),Image.Resampling.LANCZOS).save(P/'previews'/'provider-fixture.png')
