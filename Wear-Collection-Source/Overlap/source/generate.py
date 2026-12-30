#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Declarative native WFF geometry. Source coordinates are the original 480-unit dial."""
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from batch_static_draws import batch_static_draws
from math import sin,cos,pi
import json,xml.etree.ElementTree as E
P=Path(__file__).resolve().parents[1]
def N(p,t,**kw):return E.SubElement(p,t,{k:str(v) for k,v in kw.items()})
def tr(p,k,v):N(p,'Transform',target=k,value=v)
def group(p,name,x=0,y=0,w=480,h=480,**a):return N(p,'Group',name=name,x=x,y=y,width=w,height=h,**a)
def pd(p,**a):return N(p,'PartDraw',x=0,y=0,width=480,height=480,**a)
def prop(p,k,v):
 if isinstance(v,str):tr(p,k,v)
 else:p.set(k,str(v))
def line(p,x,y,u,v,c,w,cap=None,name=None):
 q=pd(p,**({'name':name} if name else {}));a=N(q,'Line',startX=0,startY=0,endX=1,endY=1)
 for k,v in [('startX',x),('startY',y),('endX',u),('endY',v)]:prop(a,k,v)
 N(a,'Stroke',color=c,thickness=w,**({'cap':cap} if cap else {}));return q,a
def image(p,res,x,y,w,h,c=None,name=None):
 q=N(p,'PartImage',x=x,y=y,width=w,height=h,**({'name':name} if name else {}),**({'tintColor':c} if c else {}));N(q,'Image',resource=res);return q
def C(p,name,expr):
 c=N(p,'Condition'); es=N(c,'Expressions');N(es,'Expression',name=name).text=expr;return group(N(c,'Compare',expression=name),'Branch_'+name)
def R(n):return f'[REFERENCE.{n}]'
def put(p,n,e,d=0):
 q=N(p,'PartDraw',x=0,y=0,width=1,height=1);node=N(q,'Line',startX=0,startY=0,endX=0,endY=0)
 N(node,'Stroke',color='#00000000',thickness=1)
 tr(node,'startX',e);N(node,'Reference',name=n,source='startX',defaultValue=d);return R(n)
def local(p,zone):N(p,'Localization',timeZone=zone,locales='en_US')
def col(n):return f'[CONFIGURATION.palette.{n}]' if n<3 else ('#FBFCFF' if n==3 else '[CONFIGURATION.palette.3]' if n==8 else '[CONFIGURATION.palette.4]' if n==9 else '[CONFIGURATION.palette.2]' if n==10 else ['#6494BA','#C6875C','#599F83','#B1BECF'][n-4])
def selector(p,name,expr,ids,w,h,x,y,tint):
 g=group(p,name,x,y,w,h);cc=N(g,'Condition');es=N(cc,'Expressions')
 for key,num in ids:N(es,'Expression',name=f'v{num}').text=f'({expr}) == {num}'
 for key,num in ids:image(N(cc,'Compare',expression=f'v{num}'),key,0,0,w,h,tint)
 return g
def text(p,name,x,y,w,h,size,expr,c,spacing=0,template='%s'):
 q=N(p,'PartText',name=name,x=x,y=y,width=w,height=h)
 a=N(q,'Text',align='CENTER',maxLines=1)
 f=N(a,'Font',family='overlap_inter',size=size,color=c,letterSpacing=spacing)
 t=N(f,'Template');t.text=template
 for val in ([expr] if isinstance(expr,str) else expr):N(t,'Parameter',expression=val)
 return q
def circ(p,x,y,r,c,name):
 q=pd(p,name=name);a=N(q,'Ellipse',x=0,y=0,width=2*r,height=2*r)
 prop(a,'x',f'({x})-{r}' if isinstance(x,str) else x-r);prop(a,'y',f'({y})-{r}' if isinstance(y,str) else y-r);N(a,'Fill',color=c);return a
root=E.Element('WatchFace',width='480',height='480',clipShape='CIRCLE')
N(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL');N(root,'Metadata',key='PREVIEW_TIME',value='10:09:16')
cfg=N(root,'UserConfigurations')
pal=N(cfg,'ColorConfiguration',id='palette',displayName='setting_palette',defaultValue='original')
palettes={
 'original':('Ice and amber','#63C8FF #FFB25C #54F6BC #FBFCFF #6494BA #C6875C #599F83 #B1BECF #1C90F7 #FF7B22 #63FFDD'),
 'orchid':('Orchid and lime','#CCAAFF #CFD77B #77E7E3 #FAF5FF #9881BB #939A5A #5CADA9 #B9B5C8 #945ED7 #8CA536 #78E9E8'),
 'coral':('Coral and sea','#FF927D #77D8E2 #D4F59E #F7F9F9 #B97062 #5599A5 #8FA96B #B6BCC2 #E85F4D #339EAD #C5E18A')}
for key,(label,cs) in palettes.items():N(pal,'ColorOption',id=key,displayName='palette_'+key,colors=' '.join(cs.split()[:3]+cs.split()[8:10]))
N(pal,'ColorOption',id='tropic',displayName='palette_tropic',colors='#64E1D0 #F9CE78 #C1AEFC #2DA99A #C59035')
N(pal,'ColorOption',id='rose',displayName='palette_rose',colors='#FF9EBB #B4ACF6 #95ECCF #D8598C #7860D4')
N(pal,'ColorOption',id='lemon',displayName='palette_lemon',colors='#E7D76B #8FCDF7 #F5AF9A #ADA03A #387EB3')
N(pal,'ColorOption',id='frost',displayName='palette_frost',colors='#9CF0EF #92ADFF #F0C2FF #41A9AB #536BDA')
city=N(cfg,'ListConfiguration',id='city',displayName='setting_city',defaultValue='tokyo')
cities={'tokyo':('Tokyo','Asia/Tokyo','TYO'),'dubai':('Dubai','Asia/Dubai','DXB'),'london':('London','Europe/London','LON')}
for key,(label,z,s) in cities.items():N(city,'ListOption',id=key,displayName='city_'+key)
scene=N(root,'Scene',backgroundColor='#000000')
# All clock and city times use IANA localization, never device-relative guessed offsets.
mathhome=group(scene,'HomeTime');N(mathhome,'Localization',locales='en_US')
put(mathhome,'homeHour','[HOUR_0_23]');put(mathhome,'homeMinute','[MINUTE]')
put(mathhome,'homeOffset','[TIMEZONE_OFFSET_MINUTES_DST]',0)
put(mathhome,'homeMonth','[MONTH]',12)
put(mathhome,'homeDay','[DAY]',29)
put(mathhome,'homeWeekday','[DAY_OF_WEEK]',3)
for key,(label,z,s) in cities.items():
 m=group(scene,'Time_'+key);local(m,z)
 put(m,key+'Hour','[HOUR_0_23]');put(m,key+'Minute','[MINUTE]');put(m,key+'Offset','[TIMEZONE_OFFSET_MINUTES_DST]',{'tokyo':540,'dubai':240,'london':0}[key])
calc=group(scene,'ScheduleMath')
put(calc,'localMinutes',f'{R("homeHour")}*60+{R("homeMinute")}')
def pick(suffix):
 return f'[CONFIGURATION.city] == "tokyo" ? {R("tokyo"+suffix)} : [CONFIGURATION.city] == "dubai" ? {R("dubai"+suffix)} : {R("london"+suffix)}'
put(calc,'peerHour',pick('Hour'));put(calc,'peerMinute',pick('Minute'));put(calc,'peerOffset',pick('Offset'))
# Normalize the IANA offset difference to the nearest wall-clock day so
# half/quarter-hour offsets and the international date line are valid.
put(calc,'offset',f'(({R("peerOffset")}-{R("homeOffset")}+2160)%1440)-720',0)
# A schedule is an estimate using current civil offsets, not a presence
# indicator. WFF cannot query the OS for future DST transitions.
put(calc,'scheduledOffset',R('offset'))
put(calc,'openStart',f'{R("offset")}<0?480-{R("offset")}:480')
put(calc,'openEnd',f'{R("offset")}>0?1200-{R("offset")}:1200')
put(calc,'known',f'{R("openEnd")}>{R("openStart")}?1:0')
put(calc,'isOpen',f'{R("known")}==1 && {R("localMinutes")} >= {R("openStart")} && {R("localMinutes")} < {R("openEnd")} ? 1:0')
put(calc,'left',f'{R("known")}==0?0:({R("isOpen")}==1?{R("openEnd")}-{R("localMinutes")}:{R("localMinutes")}<{R("openStart")}?{R("openStart")}-{R("localMinutes")}:1440-{R("localMinutes")}+{R("openStart")})')
for i,e in enumerate([f'floor({R("homeHour")}/10)',f'{R("homeHour")}%10',f'floor({R("homeMinute")}/10)',f'{R("homeMinute")}%10']):
 put(calc,f'digit{i}',e)
 put(calc,f'wide{i}',f'{R(f"digit{i}")} == 1 ? 38 : 64',64)
put(calc,'total','+'.join(R(f'wide{i}') for i in range(4))+'+63',319)
put(calc,'kx',f'clamp(304/{R("total")},0,1.07)',304/319)
def choice(p,amb):
 base=group(p,'Ambient' if amb else 'Active',alpha=0 if amb else 255)
 N(base,'Variant',mode='AMBIENT',target='alpha',value=255 if amb else 0)
 return base
def clock(p,a):
 # Original 176 center and 1.02 y scale; group pivot is the local 0,0.
 g=group(p,'HourDigits',0,0,480,480,pivotX=0,pivotY=0)
 tr(g,'x',f'240-{R("total")}*{R("kx")}/2')
 tr(g,'y','176-82*1.02');tr(g,'scaleX',R('kx'));tr(g,'scaleY','1.02')
 for i in range(4):
  before='+'.join(R(f'wide{j}') for j in range(i)) or '0'
  x=f'({before})+{i*12+(27 if i>=2 else 0)}-8'
  q=selector(g,f'Digit_{i}',R(f'digit{i}'),[(f'overlap_digit_{a}_{d}',d) for d in range(10)],80,164,0,0,col(7 if a else 3))
  tr(q,'x',x)
 q=image(g,f'overlap_colon_{a}',0,0,31,164,col(7 if a else 3),'Colon')
 tr(q,'x',f'{R("wide0")}+{R("wide1")}+24-8')
def hhmm(hour,minute):
 return f'numberFormat("00",{hour})+":"+numberFormat("00",{minute})'
def endpoints(d):return ('m'+str(-d)) if d<0 else ('p'+str(d))
for a in (0,1):
 p=choice(scene,a)
 blue,warm,mint,ink=[col(i) for i in ([4,5,6,7] if a else [0,1,2,3])]
 image(p,f'overlap_bezel_{a}',0,0,480,480)
 if not a:
  # Active-only seconds trail: draw only the 24 visible fading ticks using tiny
  # 12x30 PartDraws with alpha on the PartDraw (zero 480x480 Group saveLayers!).
  t_idx=put(p,'trailIdx','floor(([SECOND]+[MILLISECOND]/1000)*2)',0)
  t_sub=put(p,'trailSub','(([SECOND]+[MILLISECOND]/1000)*2)%1',0)
  for k in range(24):
   slot=f'(({t_idx}-{k}+120)%120)'
   glow=f'pow(clamp(1-({t_sub}+{k})/24,0,1),1.25)'
   tg=group(p,f'Trail_{k}',0,0,480,480,pivotX=.5,pivotY=.5)
   tr(tg,'angle',f'{slot}*3')
   tpd=N(tg,'PartDraw',name=f'TrailTick_{k}',x=234,y=6,width=12,height=30)
   tr(tpd,'alpha',f'round(255*{glow})')
   ln=N(tpd,'Line',startX=6,startY=4,endX=6,endY=17)
   tr(ln,'endY',f'({slot}%10==0?17:11)+6*{glow}')
   st=N(ln,'Stroke',color=blue,thickness=2.9,cap='ROUND')
   tr(st,'thickness',f'{slot}%10==0?3.6:2.9')
  marker=group(p,'SecondsCursor',0,0,480,480,pivotX=.5,pivotY=.5)
  tr(marker,'angle','([SECOND]+[MILLISECOND]/1000)*6')
  line(marker,240,9,240,29,'#000000',7,'ROUND')
  line(marker,240,9,240,29,ink,4.4,'ROUND')
 date=group(p,'Calendar');N(date,'Localization',locales='en_US')
 days=['SUN','MON','TUE','WED','THU','FRI','SAT'];months=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC']
 def words(src,arr):return '('+' : '.join(f'{src} == {i+1} ? "{v}"' for i,v in enumerate(arr[:-1]))+' : "'+arr[-1]+'")'
 text(date,'Date',86,56,308,32,24.06,[words('[DAY_OF_WEEK]',days),words('[MONTH]',months),'numberFormat("0",[DAY])'],blue,19/2048,template='%s %s %s')
 clock(p,a)
 if not a:image(p,'overlap_card',72,271,336,108)
 text(p,'HomeLabel',92,282,130,30,22.13,[f'numberFormat("00",{R("homeHour")})',f'numberFormat("00",{R("homeMinute")})'],blue,4/2048,template='LOC %s:%s')
 peer='([CONFIGURATION.city] == "tokyo" ? "TYO" : [CONFIGURATION.city] == "dubai" ? "DXB" : "LON")'
 text(p,'PeerLabel',258,282,130,30,22.13,[peer,f'numberFormat("00",{R("peerHour")})',f'numberFormat("00",{R("peerMinute")})'],warm,4/2048,template='%s %s:%s')
 def graph(parent,res,tint=None,name=None):
  return image(parent,res,96,307,288,60,tint,name)
 graph(p,f'overlap_grid_{a}')
 if not a:graph(p,'overlap_home_0_fill',col(8))
 graph(p,f'overlap_home_{a}_stroke',blue)
 # Preserve the authored masks for matching offsets, and draw the same
 # sinusoidal lobe natively for every other valid time zone.
 for d in [240,-60,-300,-240]:
  key=endpoints(d)
  route=C(p,f'offset_{key}',f'{R("scheduledOffset")} == {d}')
  if not a:graph(route,f'overlap_peer_0_{key}_fill',col(9))
  graph(route,f'overlap_peer_{a}_{key}_stroke',warm)
  if not a:graph(route,f'overlap_common_{key}_fill',col(10))
  graph(route,f'overlap_common_{key}_stroke',mint,'OverlapInterval')
 dynamic=C(p,'dynamic_offset',' && '.join(f'{R("scheduledOffset")} != {v}' for v in [240,-60,-300,-240]))
 def curve(u):
  q=f'clamp(((({u}+{R("scheduledOffset")}+1440)%1440)-480)/720,0,1)'
  return f'361-45*pow(clamp(sin(3.141592653589793*{q}),0,1),0.86)'
 # Sample every 15 minutes, over a 24-hour wall-clock graph. The green
 # interval is drawn at its exact minute endpoints, not quantized.
 for minute in range(0,1440,15):
  start=curve(minute);end=curve(minute+15)
  q,_=line(dynamic,98+284*minute/1440,start,98+284*(minute+15)/1440,end,warm,1.6 if a else 2.6,'ROUND')
  tr(q,'alpha',f'({start}<360.999||{end}<360.999)?255:0')
  if not a:
   q,_=line(dynamic,98+284*minute/1440,curve(minute),98+284*minute/1440,361,col(9),2.2)
   tr(q,'alpha',f'{curve(minute)}<360.999?46:0')
 interval=C(dynamic,'overlap_exists',f'{R("known")}==1')
 line(interval,f'98+284*{R("openStart")}/1440',361,f'98+284*{R("openEnd")}/1440',361,mint,3.4,'ROUND','DynamicOverlapInterval')
 current=f'98+284*{R("localMinutes")}/1440'+('' if a else '+284*[SECOND]/86400')
 line(p,current,313,current,366,ink,1.8,name='HomeCursor')
 circ(p,current,361,4.8,ink,'HomeCursorDot')
 known=C(p,'known',f'{R("known")} == 1')
 active=C(known,'opened',f'{R("isOpen")} == 1')
 closed=C(known,'closed',f'{R("isOpen")} == 0')
 for par,c,lead in [(active,mint,False),(closed,ink,True)]:
  length=f'(floor({R("left")}/60) >= 10 ? 4 : floor({R("left")}/60) > 0 ? 3 : 0)+{6 if lead else 8}'
  q=image(par,'overlap_phone',0,397,19,19,c,'PhoneIcon')
  tr(q,'x',f'240-(({length})*6.25+8)-9.5')
  prefix='IN ' if lead else '';suffix='' if lead else ' LEFT'
  hours=C(par,'has_hours',f'{R("left")} >= 60');minutes=C(par,'only_minutes',f'{R("left")} < 60')
  h=f'numberFormat("0",floor({R("left")}/60))';m=f'numberFormat("00",{R("left")}%60)'
  text(hours,'CountdownHours',180,390,148,32,22.13,[h,m],c,template=prefix+'%sh %sm'+suffix)
  text(minutes,'CountdownMinutes',180,390,148,32,22.13,m,c,template=prefix+'%sm'+suffix)
 text(C(p,'unsupported',f'{R("known")} == 0'),'UnknownOffset',110,390,260,32,20,'"NO SHARED WINDOW"',ink)
slot=N(scene,'ComplicationSlot',slotId=1,displayName='setting_provider',x=190,y=422,width=100,height=28,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
N(slot,'BoundingRoundBox',x=0,y=0,width=100,height=28,cornerRadius=14)
N(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
for typ,expr in [('SHORT_TEXT','[COMPLICATION.TEXT]'),('RANGED_VALUE','textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')]:
 comp=N(slot,'Complication',type=typ)
 pt=N(comp,'PartText',x=0,y=0,width=100,height=28)
 tx=N(pt,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
 font=N(tx,'Font',family='SYNC_TO_DEVICE',size=16,color=col(3));template=N(font,'Template');template.text='%s';N(template,'Parameter',expression=expr)
comp=N(slot,'Complication',type='MONOCHROMATIC_IMAGE')
img=N(comp,'PartImage',x=37,y=1,width=26,height=26,tintColor=col(3));N(img,'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
N(slot,'Complication',type='EMPTY')
batch_static_draws(root);E.indent(root,space='  ');E.ElementTree(root).write(P/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
