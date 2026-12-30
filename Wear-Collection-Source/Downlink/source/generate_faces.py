from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
from metric_slot import build_metric_slot
from PIL import Image,ImageDraw,ImageFont
import math,json,datetime,shutil,xml.etree.ElementTree as E
root=Path(__file__).resolve().parent.parent
orig=root.parent.parent/'wear12-input/unpacked/Wear-Quartet/Ideas'
def el(p,tag,**attrs):return E.SubElement(p,tag,{k:str(v) for k,v in attrs.items()})
def part(p,name,x,y,w,h,**kw):
 e=el(p,'PartImage',x=x,y=y,width=w,height=h,**kw);el(e,'Image',resource=name);return e
def trans(e,target,value,anim=False):
 t=el(e,'Transform',target=target,value=value)
 if anim:el(t,'Animation',duration='0.96',interpolation='LINEAR')
def group(scene,aod):
 g=el(scene,'Group',name='Ambient' if aod else 'Active',x=0,y=0,width=480,height=480,alpha=0 if aod else 255);el(g,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0);return g
def cond(p,exprs):
 c=el(p,'Condition');ex=el(c,'Expressions')
 for i,e in enumerate(exprs):el(ex,'Expression',name='v'+str(i)).text=e
 return [el(c,'Compare',expression='v'+str(i)) for i in range(len(exprs))]
def text(p,x,y,w,h,font,size,color,fmt,exprs=()):
 q=el(p,'PartText',x=x,y=y,width=w,height=h);t=el(q,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE');f=el(t,'Font',family=font,size=size,color=color);r=el(f,'Template');r.text=fmt
 for i in exprs:el(r,'Parameter',expression=i)
 return q
def draw_dot(p,x,y,r,c):
 d=el(p,'PartDraw',x=0,y=0,width=480,height=480);e=el(d,'Ellipse',x=x-r,y=y-r,width=2*r,height=2*r);el(e,'Fill',color=c)
def rect(p,x,y,w,h,c):
 d=el(p,'PartDraw',x=0,y=0,width=480,height=480);e=el(d,'Rectangle',x=x,y=y,width=w,height=h);el(e,'Fill',color=c)
def digits(p,positions,aod):
 for (x,y,w,h),exp in zip(positions,['floor(([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12]) / 10)','([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12]) % 10','floor([MINUTE] / 10)','[MINUTE] % 10']):
  for i,q in enumerate(cond(p,[f'({exp}) == {i}' for i in range(10)])):part(q,('night_' if aod else 'digit_')+str(i),x,y,w,h)
def write(p,r):normalize_tree(r);E.indent(r);(p/'res/raw/watchface.xml').write_text(E.tostring(r,encoding='unicode'))
dow='[DAY_OF_WEEK] == 1 ? "SUN" : [DAY_OF_WEEK] == 2 ? "MON" : [DAY_OF_WEEK] == 3 ? "TUE" : [DAY_OF_WEEK] == 4 ? "WED" : [DAY_OF_WEEK] == 5 ? "THU" : [DAY_OF_WEEK] == 6 ? "FRI" : "SAT"'
mon='[MONTH] == 1 ? "JAN" : [MONTH] == 2 ? "FEB" : [MONTH] == 3 ? "MAR" : [MONTH] == 4 ? "APR" : [MONTH] == 5 ? "MAY" : [MONTH] == 6 ? "JUN" : [MONTH] == 7 ? "JUL" : [MONTH] == 8 ? "AUG" : [MONTH] == 9 ? "SEP" : [MONTH] == 10 ? "OCT" : [MONTH] == 11 ? "NOV" : "DEC"'
def wp(): 
 r=E.Element('WatchFace',width='480',height='480');el(r,'Metadata',key='CLOCK_TYPE',value='DIGITAL');el(r,'Metadata',key='PREVIEW_TIME',value='13:14:34');return r
def crop_globe(p):
 for f in (p/'res/drawable-nodpi').glob('globe_*.png'):
  im=Image.open(f)
  if im.size==(480,480):im.crop((0,325,480,480)).save(f)
p=root;r=wp();cfg=el(r,'UserConfigurations')
st=E.Element('resources');el(st,'string',name='app_name').text='Downlink'
def setting(ident,title,options,default):
 c=el(cfg,'ListConfiguration',id=ident,displayName='setting_'+ident,defaultValue=default)
 el(st,'string',name='setting_'+ident).text=title
 for key,label in options:
  el(c,'ListOption',id=key,displayName=ident+'_'+key);el(st,'string',name=ident+'_'+key).text=label
setting('phosphor','Time phosphor',[('original','Original green'),('amber','Amber'),('ice','Ice blue')],'original')
setting('orbit','Satellite motion',[('live','Animated sweep'),('still','Still satellite')],'live')
setting('globe','Globe display',[('live','Animated globe'),('still','Still globe'),('hidden','Hidden')],'live')
setting('status','Empty terminal status',[('calendar','Calendar'),('battery','Battery'),('none','Hidden')],'calendar')
setting('metric_icon','Metric icon',[('provider','Provider icon'),('generic','Generic metric icon'),('hidden','Hide text-metric icon')],'provider')
el(st,'string',name='metric_status').text='Terminal metric'
E.indent(st);(p/'res/values/strings.xml').write_text(E.tostring(st,encoding='unicode'))
scene=el(r,'Scene',backgroundColor='#000000')
dp=[(31.5,151,104,128),(118.5,151,104,128),(257.5,151,104,128),(344.5,151,104,128)]
# Integer positions are intentional (native half-unit centers differ from source by 0.5 px).
dp=[(round(x),y,w,h) for x,y,w,h in dp]
def choose(p,key,values):
 return cond(p,[f'[CONFIGURATION.{key}] == "{v}"' for v in values])
for aod in [False,True]:
 g=group(scene,aod)
 if not aod:
  part(g,'sky',0,0,480,480)
  live,still=choose(g,'globe',['live','still'])
  for i,c in enumerate(cond(live,[f'floor([SECOND] * 24 / 60) == {i}' for i in range(24)])):part(c,f'globe_{i:02}',0,320,480,160)
  part(still,'globe_02',0,320,480,160)
  moving,stationary=choose(g,'orbit',['live','still'])
  q=el(moving,'PartAnimatedImage',x=0,y=0,width=480,height=158)
  a=el(q,'SequenceImages',frameRate=4,thumbnail='orbit_009')
  for i in range(96):el(a,'Image',resource=f'orbit_{i:03}')
  el(q,'AnimationController',play='ON_VISIBLE',repeat='TRUE',resumePlayBack='TRUE')
  part(stationary,'orbit_009',0,0,480,158)
 else:
  # Original AOD retains satellite and stars; globe setting may hide the lower wireframe.
  shown,hidden=cond(g,['[CONFIGURATION.globe] != "hidden"','[CONFIGURATION.globe] == "hidden"'])
  part(shown,'aod_art',0,0,480,480);part(hidden,'aod_art_noglobe',0,0,480,320)
 for selection,v in zip(choose(g,'phosphor',['original','amber','ice']),['original','amber','ice']):
  suffix='' if v=='original' else '_'+v
  for (x,y,w,h),exp in zip(dp,['floor(([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12]) / 10)','([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12]) % 10','floor([MINUTE] / 10)','[MINUTE] % 10']):
   for i,q in enumerate(cond(selection,[f'({exp}) == {i}' for i in range(10)])):part(q,('night_' if aod else 'digit_')+str(i)+suffix,x,y,w,h)
  part(selection,('colon_night'+suffix) if aod else 'colon_active',220,170,40,90)
# The native editor replaces the existing terminal line. EMPTY preserves the previous calendar/battery default.
empty=build_metric_slot(scene,0,90,270,300,54,'metric_status','metricmono','#63FFA7','#397F59','#16422C','#122B1A',hide_aod=True)
date,battery=choose(empty,'status',['calendar','battery'])
part(date,'prompt',10,4,44,44)
for i,c in enumerate(cond(date,[f'[DAY_OF_WEEK] == {i+1}' for i in range(7)])):part(c,f'weekday_{i}',45,6,76,40)
for x,expr in [(119,'floor([DAY] / 10)'),(137,'[DAY] % 10')]:
 for i,c in enumerate(cond(date,[f'{expr} == {i}' for i in range(10)])):part(c,f'date_{i}',x,6,40,40)
for i,c in enumerate(cond(date,[f'[MONTH] == {i+1}' for i in range(12)])):part(c,f'month_{i}',175,6,76,40)
q=part(date,'cursor',229,4,44,44);trans(q,'alpha','[SECOND] % 2 == 0 ? 255 : 0')
part(battery,'prompt',10,4,44,44)
text(battery,52,4,200,44,'terminal',29,'#63FFA7','BATTERY %s%%',('[BATTERY_PERCENT]',))
write(p,r)
