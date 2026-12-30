from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
from batch_static_draws import batch_static_draws
from metric_slot import build_metric_slot, group as slot_group
from PIL import Image,ImageDraw,ImageFont
import math,json,datetime,shutil,xml.etree.ElementTree as E
root=Path(__file__).resolve().parent.parent
# Canonical live XML must never be overwritten by the historical manual-time generator.
if (root/"res/raw/watchface.xml").is_file():
    raise SystemExit("Canonical runtime XML exists; regenerate assets with generate-assets.py, not the historical scene generator.")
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
def write(p,r):normalize_tree(r);batch_static_draws(r);E.indent(r);(p/'res/raw/watchface.xml').write_text(E.tostring(r,encoding='unicode'))
dow='[DAY_OF_WEEK] == 1 ? "SUN" : [DAY_OF_WEEK] == 2 ? "MON" : [DAY_OF_WEEK] == 3 ? "TUE" : [DAY_OF_WEEK] == 4 ? "WED" : [DAY_OF_WEEK] == 5 ? "THU" : [DAY_OF_WEEK] == 6 ? "FRI" : "SAT"'
mon='[MONTH] == 1 ? "JAN" : [MONTH] == 2 ? "FEB" : [MONTH] == 3 ? "MAR" : [MONTH] == 4 ? "APR" : [MONTH] == 5 ? "MAY" : [MONTH] == 6 ? "JUN" : [MONTH] == 7 ? "JUL" : [MONTH] == 8 ? "AUG" : [MONTH] == 9 ? "SEP" : [MONTH] == 10 ? "OCT" : [MONTH] == 11 ? "NOV" : "DEC"'
def wp(): 
 r=E.Element('WatchFace',width='480',height='480');el(r,'Metadata',key='CLOCK_TYPE',value='DIGITAL');el(r,'Metadata',key='PREVIEW_TIME',value='10:09:05');return r
def crop_globe(p):
 for f in (p/'res/drawable-nodpi').glob('globe_*.png'):
  im=Image.open(f)
  if im.size==(480,480):im.crop((0,325,480,480)).save(f)
p=root;r=wp();cfg=el(r,'UserConfigurations');c=el(cfg,'ListConfiguration',id='deadline',displayName='deadline',defaultValue='m30')
for m in [0,5,10,15,20,25,30,35,40,45,50,55]:el(c,'ListOption',id=f'm{m}',displayName=f'target_{m}')
st=E.Element('resources');el(st,'string',name='app_name').text='PLI';el(st,'string',name='deadline').text='Repeat countdown to minute'
for m in range(0,60,5):el(st,'string',name=f'target_{m}').text=f':{m:02d}'
el(st,'string',name='extra_timer').text='Optional timer or metric'
def setting(ident,title,options,default):
 c=el(cfg,'ListConfiguration',id=ident,displayName='setting_'+ident,defaultValue=default)
 el(st,'string',name='setting_'+ident).text=title
 for key,label in options:
  el(c,'ListOption',id=key,displayName=ident+'_'+key);el(st,'string',name=ident+'_'+key).text=label
setting('paper','Paper tone',[('ivory','Original ivory'),('warm','Warm parchment'),('cool','Cool porcelain')],'ivory')
setting('pigment','Crease pigment',[('red','Original vermilion'),('blue','Cobalt blue'),('green','Jade green')],'red')
setting('timer','Countdown display',[('full','Rim and count'),('rim','Rim only'),('off','Clock only')],'full')
setting('calendar','Date',[('show','Show'),('hide','Hide')],'show')
setting('metric_icon','Metric icon',[('provider','Provider icon'),('generic','Generic metric icon'),('hidden','Hide text-metric icon')],'provider')
el(st,'string',name='primary_metric').text='Date or primary metric'
E.indent(st);(p/'res/values/strings.xml').write_text(E.tostring(st,encoding='unicode'))
target='('+' '.join(f'[CONFIGURATION.deadline] == "m{m}" ? {m} :' for m in range(0,55,5))+' 55)'
left=f'(({target} - [MINUTE] + 60) % 60)'
scene=el(r,'Scene',backgroundColor='#000000');bb=json.loads((p/'source/fold_bounds.json').read_text())
def choose(p,key,values):
 return cond(p,[f'[CONFIGURATION.{key}] == "{v}"' for v in values])
def accent_part(p,name,x,y,w,h,transform=None):
 for c,tone in zip(choose(p,'pigment',['red','blue','green']),['red','blue','green']):
  q=part(c,name+('' if tone=='red' else '_'+tone),x,y,w,h)
  if transform:trans(q,transform[0],transform[1])
for aod in [False,True]:
 g=group(scene,aod)
 if not aod:
  for c,tone in zip(choose(g,'paper',['ivory','warm','cool']),['ivory','warm','cool']):part(c,'paper'+('' if tone=='ivory' else '_'+tone),0,0,480,480)
 timer=cond(g,['[CONFIGURATION.timer] != "off"'])[0]
 # Pigment is a real bitmap family from original shaded crease surfaces, not a flat tint.
 for c,tone in zip(choose(timer,'pigment',['red','blue','green']),['red','blue','green']):
  suffix='' if tone=='red' else '_'+tone
  for i in range(60):
   x,y,X,Y=bb[i+(60 if aod else 0)];q=part(c,('tick_' if aod else 'fold_')+f'{i:02}'+suffix,x,y,X-x,Y-y);trans(q,'alpha',f'(({i} - [MINUTE] + 60) % 60) < {left} ? 255 : 0')
 pair='pair_night' if aod else 'pair'
 for i,c in enumerate(cond(g,[f'([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12]) == {i}' for i in range(24)])):part(c,pair+'_'+str(i),79,180,144,120)
 for i,c in enumerate(cond(g,[f'[MINUTE] == {i}' for i in range(60)])):part(c,pair+'_'+str(i),257,180,144,120)
 ink='#D5D1C2' if aod else '#191815';draw_dot(g,240,222,4.8 if aod else 5.5,ink);draw_dot(g,240,258,4.8 if aod else 5.5,ink)
 full=choose(g,'timer',['full'])[0]
 accent_part(full,'bell_night' if aod else 'bell_active',175,336,32,32)
 for i,c in enumerate(cond(full,[f'{left} == {i}' for i in range(60)])):part(c,('left_night' if aod else 'left')+'_'+str(i),210,334,100,36)
 text(full,182,365,116,26,'inter',16,'#A8A29A' if aod else '#6C5144','TO :%s',(f'numberFormat("00", {target})',))
 # Current minute marker remains useful in clock-only mode.
 q=part(g,'marker_night' if aod else 'marker_active',0,0,480,480);trans(q,'angle','[MINUTE] * 6')
 fresh_timer=cond(g,['[CONFIGURATION.timer] != "off"'])[0]
 accent_part(fresh_timer,'deadline_marker',0,0,480,480,('angle',f'{target} * 6'))

# Preserve old slot ID 0. It can display a compatible timer/metric data source, independent of the repeating deadline.
build_metric_slot(scene,0,160,300,160,28,'extra_timer','inter','#8E3820','#A8A29A','#D9B9A9','#403126')
# Main date region: system provider selected by user replaces the existing date. EMPTY keeps the original authored date.
empty=build_metric_slot(scene,1,135,96,210,56,'primary_metric','inter','#191815','#A8A29A','#C8BFAE','#443E32')
for aod in [False,True]:
 g=slot_group(empty,210,56,aod)
 calendar=choose(g,'calendar',['show'])[0];date='date_night' if aod else 'date'
 for i,c in enumerate(cond(calendar,[f'[DAY_OF_WEEK] == {i+1}' for i in range(7)])):part(c,date+'_week_'+str(i),47,10,60,36)
 # Original centered interpunct; relative coordinates within this slot.
 d=el(calendar,'PartDraw',x=0,y=0,width=210,height=56);e=el(d,'Ellipse',x=115.7,y=25.7,width=4.6,height=4.6);el(e,'Fill',color='#9B968D' if aod else '#191815')
 for i,c in enumerate(cond(calendar,[f'[DAY] == {i}' for i in range(1,32)]),1):part(c,date+'_day_'+str(i),129,10,36,36)
write(p,r)

# Migration is mandatory if reconstructing the scene from art sources.
import subprocess as _live_subprocess
_live_subprocess.run([_wff_sys.executable,str(root.parent/"tools/migrate-phone-data.py"),"Pli"],check=True)
