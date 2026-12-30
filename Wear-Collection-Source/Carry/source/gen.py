#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Native Carry authoring and reproducible original-outline masks.

All clock, retrace, register, calendar and weather state are native WFF
conditions/transforms; only small static typography and weather icon layers
are rasterized. No Reference graph, dynamic color Transform, custom font
fallback or pre-rendered time/face combinations.
"""
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
import argparse, json, math, shutil, subprocess, tempfile
import xml.etree.ElementTree as ET
try:
 from PIL import Image
except ImportError:
 Image = None

ROOT=Path(__file__).resolve().parents[1]
FONT=json.loads((ROOT/'source/concept/letters.json').read_text())
PALS=(
 ('glacier','#F0F4FF','#B6E7FF','#B6B3FF','#8394CC','#333954'),
 ('ivory','#FFF6E4','#FFE4AC','#BADEFF','#A69FB9','#383344'),
 ('mono','#FFFFFF','#F1F5FF','#D3D7E5','#9BA3B4','#343944'),
)
PALS += (
    ('sage', '#F3F8E8', '#D3ECA8', '#8FD7BF', '#88A18E', '#30483B'),
    ('dusk', '#F8EDF9', '#F4B9D5', '#C6B0F2', '#A68CBD', '#40314E'),
    ('coral', '#FFF0E4', '#FFC2A3', '#FFCA83', '#B49E87', '#493529'),
    ('deepsea', '#E1FAFC', '#8FE6EF', '#9EBBFF', '#7195B2', '#263B52'),
)
WEEK=('MON','TUE','WED','THU','FRI','SAT','SUN')
def fmt(v):
 return ('%.8f'%v).rstrip('0').rstrip('.') if isinstance(v,float) else str(v)
def mix(a,b,t):
 return '#'+''.join('%02X'%math.floor(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t+.5) for i in (1,3,5))
def colors(p):
 _,paper,cold,purple,mid,dim=p
 return (paper,cold,purple,mid,dim,mix(paper,mid,.77),mix(cold,mid,.32),mix(purple,mid,.25),mix(mid,dim,.5))
def C(i):
 if i>=5:return {5:(C(0),C(3),.77),6:(C(1),C(3),.32),7:(C(2),C(3),.25),8:(C(3),C(4),.5)}[i]
 return '[CONFIGURATION.palette.%d]'%i
def pos(a,r):return 240+r*math.sin(math.radians(a)),240-r*math.cos(math.radians(a))
def hour(a):return -67+134*a/11
def minute(a):return 247-134*a/60
def smooth(t,a,b):
 s=f'clamp((({t})-{fmt(a)})/{fmt(b-a)},0,1)'
 # pow(s,2), as authored; no hidden reference or undocumented function.
 return f'(pow({s},2)*(3-2*{s}))'
def sec():return '[SECOND_MILLISECOND]'
def previous_h():return '([MINUTE] == 0 ? ([HOUR_1_12] == 1 ? 12 : [HOUR_1_12]-1) : [HOUR_1_12])'
def prev_m():return '(([MINUTE]+59)%60)'
def upper_angle(aod):
 a='[HOUR_1_12]-1'
 if not aod:
  q=smooth(sec(),.1,.5)
  a+=f'+([MINUTE] == 0 ? ({previous_h()}-[HOUR_1_12])*(1-{q}) : 0)'
 return f'(-67+134*({a})/11)'
def lower_angle(aod):
 a='[MINUTE]'
 if not aod:
  p=f'([MINUTE] == 0 ? {smooth(sec(),0,.54)} : {smooth(sec(),0,.26)})'
  adv=smooth(sec(),59.6,60)
  a+=f'+([MINUTE] == 0 ? 60 : -1)*(1-{p})+([MINUTE] == 59 ? {adv} : 0)'
 return f'(247-134*({a})/60)'
def geom(a,shift,back):
 # Exact virtual telescope: normalized vector from offset pivot to circular track.
 sn=f'sin(rad({a}))';cs=f'cos(rad({a}))'
 d=f'sqrt(25101{300*shift:+d}*{cs})'
 f=f'(1-{back}/{d})'
 return f'240+150*{sn}*{f}',f'{240+shift}+({-shift}-150*{cs})*{f}'
def moving_point(a,r):
 return f'(240+{fmt(r)}*sin(rad({a})))',f'(240-{fmt(r)}*cos(rad({a})))'
def N(p,tag,**a):return ET.SubElement(p,tag,{k:fmt(v) for k,v in a.items()})
def tr(p,key,val):N(p,'Transform',target=key,value=fmt(val))
def val(p,key,value,default=0):
 if isinstance(value,str):p.set(key,fmt(default));tr(p,key,value)
 else:p.set(key,fmt(value))
GROUP_COUNT=0
def group(p,name=None,x=0,y=0,w=480,h=480,**a):
 global GROUP_COUNT
 GROUP_COUNT+=1
 q=N(p,'Group',x=0 if isinstance(x,str) else x,y=0 if isinstance(y,str) else y,width=w,height=h,name=name or f'Layer{GROUP_COUNT}',**a)
 if isinstance(x,str):tr(q,'x',x)
 if isinstance(y,str):tr(q,'y',y)
 return q
def draw(p):return group(p)
def layer(p,tag,col,**attrs):
 # WFF permits at most five colors per ColorOption. Ambient mixes are
 # represented as two source-color vector/image layers, not extra settings.
 # Use the same geometry twice; solid interior colors blend as authored.
 cols=[(col,255)] if isinstance(col,str) else [(col[0],255),(col[1],math.floor(255*col[2]+.5))]
 for color,alpha in cols:
  pd=N(p,'PartDraw',x=0,y=0,width=480,height=480,alpha=alpha)
  yield N(pd,tag,**attrs),color
def opacity(p,expr):
 tr(p,'alpha',f'round(255*clamp({expr},0,1))')
def mode(p,name,aod):
 q=group(p,name,alpha=0 if aod else 255)
 N(q,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0)
 return q
def cond(p,expr):
 q=N(p,'Condition');e=N(q,'Expressions');N(e,'Expression',name='yes').text=expr
 return N(q,'Compare',expression='yes')
def cases(p,expr,values):
 q=N(p,'Condition');e=N(q,'Expressions');values=list(values)
 for i,value in enumerate(values):
  N(e,'Expression',name=f'v{i}').text=f'({expr}) == {value}'
 return {v:N(q,'Compare',expression=f'v{i}') for i,v in enumerate(values)}
def line(pd,x1,y1,x2,y2,col,width):
 for q,color in layer(pd,'Line',col,startX=0,startY=0,endX=1,endY=1):
  stroke=N(q,'Stroke',color=color,thickness=1 if isinstance(width,str) else width,cap='ROUND')
  if isinstance(width,str):tr(stroke,'thickness',width)
  for k,v in (('startX',x1),('startY',y1),('endX',x2),('endY',y2)):val(q,k,v)
def sub(a,b):return f'({a})-{fmt(b)}' if isinstance(a,str) else a-b
def circle(pd,x,y,r,col,stroke=None):
 for q,color in layer(pd,'Ellipse',col,x=0,y=0,width=2*r,height=2*r):
  if stroke is None:N(q,'Fill',color=color)
  else:N(q,'Stroke',color=color,thickness=stroke)
  val(q,'x',sub(x,r));val(q,'y',sub(y,r))
def arc(pd,r,a,b,col,width):
 for q,color in layer(pd,'Arc',col,centerX=240,centerY=240,width=2*r,height=2*r,direction='CLOCKWISE',startAngle=0,endAngle=1):
  stroke=N(q,'Stroke',color=color,thickness=1 if isinstance(width,str) else width,cap='ROUND')
  if isinstance(width,str):tr(stroke,'thickness',width)
  val(q,'startAngle',a);val(q,'endAngle',b)
def rect(pd,x,y,w,h,r,col):
 for q,color in layer(pd,'RoundRectangle',col,x=x,y=y,width=w,height=h,cornerRadiusX=r,cornerRadiusY=r):
  N(q,'Fill',color=color)
def image(p,r,x,y,w,h,col):
 # Subpixel positions use documented native x/y transforms, not static full-face PNGs.
 cols=[(col,255)] if isinstance(col,str) else [(col[0],255),(col[1],math.floor(255*col[2]+.5))]
 for color,alpha in cols:
  q=N(p,'PartImage',x=round(x) if not isinstance(x,str) else 0,y=round(y) if not isinstance(y,str) else 0,width=w,height=h,tintColor=color,alpha=alpha)
  N(q,'Image',resource=r)
  if isinstance(x,str) or x!=round(x):tr(q,'x',x)
  if isinstance(y,str) or y!=round(y):tr(q,'y',y)
 return q
def centered_mask(p,r,x,y,w,h,col):return image(p,r,x-w/2,y-h/2,w,h,col)

# The original outline cache defines exact metrics and cap-height, rather than
# trusting the installed device font. Small individual glyphs are shared.
def glyph(ch,face):return FONT[face][ch]
def cap(face):return glyph('H',face)[1][3]
def width(s,face,track):
 raw=FONT[face]
 first=raw[s[0]][1][0];last=raw[s[-1]]
 return sum(raw[c][2]+track for c in s)-track-last[2]+last[1][2]-first
def label_body(s,x,y,h,face,track,limit):
 raw=FONT[face];w=width(s,face,track);k=min(h/cap(face),limit/w)
 dx=-raw[s[0]][1][0];out=[]
 for c in s:
  d,b,ad=raw[c]
  if d:out.append(f'<path d="{d}" transform="translate({fmt(dx)} 0)"/>')
  dx+=ad+track
 return f'<g fill="#fff" transform="translate({fmt(x-w*k/2)} {fmt(y+cap(face)*.5*k)}) scale({fmt(k)} {fmt(-k)})">'+''.join(out)+'</g>'
def crop(ch,face,h):
 d,b,advance=glyph(ch,face);k=h/cap(face)
 x=math.floor(b[0]*k)-2;y=math.floor(-b[3]*k)-2
 w=math.ceil(b[2]*k)+2-x;z=math.ceil(-b[1]*k)+2-y
 return x,y,w,z
def resource(ch,prefix):
 return prefix+'_'+({'-':'minus',':':'colon','°':'degree'}.get(ch,ch))
def cropped_body(ch,face,h):
 d,b,adv=glyph(ch,face);x,y,w,z=crop(ch,face,h)
 return w,z,f'<path fill="#fff" transform="translate({-x} {-y}) scale({fmt(h/cap(face))} {fmt(-h/cap(face))})" d="{d}"/>'
def lookup(expr,arr):
 return '('+' : '.join(f'({expr}) == {i} ? {fmt(v)}' for i,v in enumerate(arr[:-1]))+' : '+fmt(arr[-1])+')'
def advance(ch,face,h,track=0):return (glyph(ch,face)[2]+track)*h/cap(face)
def edge(ch,face,h,i):return glyph(ch,face)[1][i]*h/cap(face)
def digs_metrics(expr,face,h,track=0):
 return lookup(expr,[advance(str(i),face,h,track) for i in range(10)])
def edge_metrics(expr,face,h,i):return lookup(expr,[edge(str(j),face,h,i) for j in range(10)])
def glyph_image(p,ch,prefix,face,h,x,y,col):
 ox,oy,w,z=crop(ch,face,h);return image(p,resource(ch,prefix),x+ox,y+oy,w,z,col)
def digit(p,expr,prefix,face,h,x,y,col,possible=range(10)):
 # Position is evaluated once per digit group, then pick one reusable glyph.
 g=group(p,x=x,y=0,w=100,h=100)
 for i,q in cases(g,expr,possible).items():glyph_image(q,str(i),prefix,face,h,4,y,col)
 return g
def digital(p,h,m,dy,alpha,col):
 # Reconstruct original 5-character label geometry from exact glyph metrics.
 # 720 combinations all fit at the authored 48-unit cap-height.
 face='lens';size=48;track=-41
 ht=f'round(floor(({h})/10))';hu=f'(({h})%10)';mt=f'round(floor(({m})/10))';mu=f'(({m})%10)'
 A=[digs_metrics(d,face,size,track) for d in (ht,hu,mt)]
 colon=advance(':',face,size,track)
 left=edge_metrics(ht,face,size,0);right=edge_metrics(mu,face,size,2)
 total=f'({A[0]}+{A[1]}+{fmt(colon)}+{A[2]}+{right}-{left})'
 x=f'(236-({total})/2-{left})' # 4-unit internal padding.
 g=group(p,x=x,y=dy,w=220,h=100)
 if alpha is not None:opacity(g,alpha)
 # group local baseline 64, moved vertically to the actual y=264 via child origin.
 # y=dy includes 200 design units; origins only depend on clock digits.
 for expr,dx,possible in (
  (ht,0,(0,1)),(hu,A[0],range(10)),(mt,f'({A[0]}+{A[1]}+{fmt(colon)})',range(6)),(mu,f'({A[0]}+{A[1]}+{fmt(colon)}+{A[2]})',range(10))
 ):digit(g,expr,'time','lens',size,dx,64,col,possible)
 cg=group(g,x=f'({A[0]}+{A[1]})',w=50,h=100)
 glyph_image(cg,':','time','lens',size,4,64,col)

# Weather drawing is original Carry cloud geometry, with our own tiny masks
# for genuine weather codes. Only small icon layers are rasterized.
def weather_bodies():
 cloud='M-7 8A5 5 0 0 1 -7 -2A8 8 0 0 1 8 -1A4.6 4.6 0 0 1 8 8Z'
 def path(d,fill='white',stroke='none',width=0):return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
 def circle_(x,y,r):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="white"/>'
 # Role arrays (iris, dark subtracting border, cold). White masks carry no palette.
 conditions={
  'partly':(circle_(-3,-5,6.8),path(cloud,'white','white',1.5),path(cloud)),
  'cloud':('', '',path(cloud)),
  'sun':('', '',circle_(0,0,7)+''.join(path(f'M{fmt(10*math.cos(i*math.pi/4))} {fmt(10*math.sin(i*math.pi/4))}L{fmt(13*math.cos(i*math.pi/4))} {fmt(13*math.sin(i*math.pi/4))}','none','white',1.9) for i in range(8))),
  'moon':('', '',path('M7 -10A11 11 0 1 0 10 7A9 9 0 0 1 7 -10')),
  'fog':('', '',path('M-10 -5H7 M-12 0H12 M-8 5H8','none','white',2.3)),
  'wind':('', '',path('M-12 -5H7Q12 -5 10 -9 M-12 0H12 M-9 5H3Q8 5 7 10','none','white',2.3)),
  'unknown':('', '',path('M0 -10L10 0L0 10L-10 0Z M-4 4L4 -4','none','white',1.8)),
 }
 def wet(name,marks):
  conditions[name]=(marks,path(cloud,'white','white',1.5),path(cloud))
 wet('rain',path('M-6 10L-8 14 M1 10L-1 14 M8 10L6 14','none','white',1.8))
 wet('rain_light',path('M-3 10L-5 13 M5 10L3 13','none','white',1.8))
 wet('rain_heavy',path('M-8 9L-11 15 M-1 9L-4 15 M6 9L3 15 M11 9L8 15','none','white',2))
 wet('snow',circle_(-7,12,1.8)+circle_(0,14,1.8)+circle_(7,12,1.8))
 wet('snow_light',circle_(-4,12,1.6)+circle_(4,12,1.6))
 wet('snow_heavy',circle_(-9,11,1.7)+circle_(-4,15,1.7)+circle_(2,11,1.7)+circle_(8,15,1.7))
 wet('sleet',path('M-4 9L-6 14','none','white',2)+circle_(5,13,2))
 wet('thunder',path('M0 7L-5 13H0L-2 17L8 9H3L5 5Z'))
 return conditions
WEATHER=weather_bodies()
def icon(p,name,aod):
 ice=C(6 if aod else 1);iris=C(7 if aod else 2)
 for i,c in enumerate((iris,'#000000',ice)):
  if WEATHER[name][i]:centered_mask(p,f'wx_{name}_{i}',405,225,40,48,c)
def weather_glyphs(p,aod):
 col=C(5 if aod else 0)
 temp='[WEATHER.TEMPERATURE]';absval=f'round(abs({temp}))';valid=f'([WEATHER.IS_AVAILABLE] && {temp} >= -99 && {temp} <= 199)'
 # No invented readings. All ordinary Celsius/Fahrenheit temperatures retain
 # the original 20-unit cap and 52-unit maximum ink width; out-of-range or
 # absent readings get an explicit unavailable value.
 q=cond(p,valid)
 face='small';size=20.;neg=f'({temp}<0)';tens=f'round(floor({absval}/10))%10';hund=f'round(floor({absval}/100))';unit=f'({absval}%10)'
 S=advance('-',face,size);H=digs_metrics(hund,face,size);T=digs_metrics(tens,face,size);U=digs_metrics(unit,face,size)
 a=f'({neg} ? {fmt(S)} : 0)';b=f'({absval} >= 100 ? {H} : 0)';c=f'({absval} >= 10 ? {T} : 0)'
 left=f'({neg} ? {fmt(edge("-",face,size,0))} : ({absval} >=100 ? {edge_metrics(hund,face,size,0)} : ({absval} >=10 ? {edge_metrics(tens,face,size,0)} : {edge_metrics(unit,face,size,0)})))'
 right=edge('°',face,size,2)
 w=f'({a}+{b}+{c}+{U}+{fmt(right)}-{left})'
 scale=f'clamp(52/{w},0,1)'
 g=group(q,x=f'(407-({w}/2+{left}+4)*{scale})',y=f'(258-20*{scale})',w=78,h=55,pivotX=0,pivotY=0)
 tr(g,'scaleX',scale);tr(g,'scaleY',scale)
 glyph_image(cond(g,neg),'-','temp',face,size,4,30,col)
 digit(cond(g,f'{absval} >= 100'),hund,'temp',face,size,a,30,col,(1,))
 digit(cond(g,f'{absval} >= 10'),tens,'temp',face,size,f'({a}+{b})',30,col)
 digit(g,unit,'temp',face,size,f'({a}+{b}+{c})',30,col)
 dg=group(g,x=f'({a}+{b}+{c}+{U})',w=26,h=55)
 glyph_image(dg,'°','temp',face,size,4,30,col)
 centered_mask(cond(p,f'!{valid}'),'temp_unknown',407,258,56,30,col)
def weather(p,aod):
 available='[WEATHER.IS_AVAILABLE]';code='[WEATHER.CONDITION]'
 q=cond(p,available)
 condgroups={0:'unknown',1:'clear',2:'cloud',3:'fog',4:'rain_heavy',5:'snow_heavy',6:'rain',7:'snow',8:'sun',9:'thunder',10:'sleet',11:'snow_light',12:'rain_light',13:'fog',14:'partly',15:'wind'}
 for i,case in cases(q,code,range(16)).items():
  name=condgroups[i]
  if name=='clear':
   icon(cond(case,'[WEATHER.IS_DAY]'),'sun',aod);icon(cond(case,'![WEATHER.IS_DAY]'),'moon',aod)
  else:icon(case,name,aod)
 icon(cond(p,f'!{available} || {code}<0 || {code}>15'),'unknown',aod)
 weather_glyphs(p,aod)
 # A stale but available weather report remains visible with a small indicator.
 circle(draw(cond(p,f'{available} && [WEATHER.IS_ERROR]')),424,214,2.5,C(7 if aod else 2))
 if not aod:
  valid=f'({available} && [WEATHER.DAY_TEMPERATURE_HIGH] > [WEATHER.DAY_TEMPERATURE_LOW])'
  gauge=draw(cond(p,available));arc(gauge,124,76,104,C(4),3)
  q=cond(p,valid);d=draw(q)
  a='(104-28*clamp(([WEATHER.TEMPERATURE]-[WEATHER.DAY_TEMPERATURE_LOW])/clamp([WEATHER.DAY_TEMPERATURE_HIGH]-[WEATHER.DAY_TEMPERATURE_LOW],1,10000),0,1))'
  # A zero-length native arc may render a full oval, so suppress it at 104.
  arc(draw(cond(q,f'{a}<103.999')),124,a,104,C(1),3)
  x,y=moving_point(a,124);circle(d,x,y,6,'#000000');circle(d,x,y,4,C(1))
def pointer(p,a,shift,col,hollow,aod):
 pd=draw(p);base=(240,240+shift)
 x,y=geom(a,shift,19 if hollow else 11)
 w=15-2*int(aod) if hollow else 7-2*int(aod)
 line(pd,*base,x,y,col,w)
 if hollow:line(pd,*base,x,y,'#000000',w-7+2*int(aod))
 else:
  x6,y6=geom(a,shift,6);x16,y16=geom(a,shift,16)
  circle(pd,x6,y6,8.5,'#000000');line(pd,x16,y16,x6,y6,col,w);circle(pd,x6,y6,5.3-int(aod),col)
 circle(pd,*base,10.2,'#000000');circle(pd,*base,7,col,4-int(aod));circle(pd,*base,4.8,'#000000')
def register(p):
 # Decouple static outer register states (1 Hz integer [SECOND]) from brief
 # transitions, keeping animated PartDraw & MILLISECOND token counts tiny.
 ms='([MILLISECOND]/1000)'
 clearing=cond(p,'[SECOND] == 0')
 cd_dim=draw(clearing)
 for i in range(6):
  a=i*60+6
  # Static dim teeth beneath 6 dissolving sealed cyan arcs (replaces 240 PartDraws -> 7).
  for k in range(10):
   angle=a+48*k/9;sn=math.sin(math.radians(angle));cs=math.cos(math.radians(angle))
   size=7 if k in (0,9) else 5
   line(cd_dim,240+(214-size)*sn,240-(214-size)*cs,240+(214+size)*sn,240-(214+size)*cs,C(3),4.2)
  clear=smooth(ms,.042*(5-i),.042*(5-i)+.24)
  fade=draw(clearing);opacity(fade,f'1-{clear}')
  arc(fade,214,a,a+48,C(1),8.4)
 # Steady state for [SECOND] >= 1: zero MILLISECOND on all 60 resting teeth/arcs.
 steady=cond(p,'[SECOND] >= 1')
 for i in range(6):
  a=i*60+6
  arc(draw(cond(steady,f'[SECOND] >= {10*(i+1)+1}')),214,a,a+48,C(1),8.4)
  open_sec=cond(steady,f'[SECOND] < {10*(i+1)}')
  for k in range(10):
   angle=a+48*k/9;sn=math.sin(math.radians(angle));cs=math.cos(math.radians(angle))
   size=7 if k in (0,9) else 5
   x1=240+(214-size)*sn;y1=240-(214-size)*cs
   x2=240+(214+size)*sn;y2=240-(214+size)*cs
   tsec=10*i+k+1
   if k==9:
    line(draw(open_sec),x1,y1,x2,y2,C(3),4.2)
   else:
    line(draw(cond(open_sec,f'[SECOND] < {tsec}')),x1,y1,x2,y2,C(3),4.2)
    line(draw(cond(open_sec,f'[SECOND] > {tsec}')),x1,y1,x2,y2,C(1),4.2)
 # Single active fading tooth (only when [SECOND]>=1 and [SECOND]%10!=0).
 active_tooth=cond(steady,'[SECOND] % 10 != 0')
 tg=group(active_tooth)
 tr(tg,'angle','floor([SECOND]/10)*60+6+48*(([SECOND]-1)%10)/9')
 line(draw(cond(tg,'([SECOND]-1)%10 == 0')),240,240-214+7,240,240-214-7,C(3),4.2)
 line(draw(cond(tg,'([SECOND]-1)%10 != 0')),240,240-214+5,240,240-214-5,C(3),4.2)
 tglow=group(tg);opacity(tglow,smooth(ms,0,.15))
 line(draw(cond(tglow,'([SECOND]-1)%10 == 0')),240,240-214+7,240,240-214-7,C(1),4.2)
 line(draw(cond(tglow,'([SECOND]-1)%10 != 0')),240,240-214+5,240,240-214-5,C(1),4.2)
 # Single sealing sector (seconds 10, 20, 30, 40, 50): 10 lit teeth fading into 1 solid arc.
 sealing=cond(steady,'[SECOND] == 10 || [SECOND] == 20 || [SECOND] == 30 || [SECOND] == 40 || [SECOND] == 50')
 sg=group(sealing)
 tr(sg,'angle','(floor([SECOND]/10)-1)*60')
 seal_s=smooth(ms,0,.32)
 st_g=draw(sg);opacity(st_g,f'1-{seal_s}')
 for k in range(10):
  angle=6+48*k/9;sn=math.sin(math.radians(angle));cs=math.cos(math.radians(angle))
  size=7 if k in (0,9) else 5
  line(st_g,240+(214-size)*sn,240-(214-size)*cs,240+(214+size)*sn,240-(214+size)*cs,C(1),4.2)
 sa_g=draw(sg);opacity(sa_g,seal_s)
 arc(sa_g,214,6,54,C(1),f'(4.2+4.2*{seal_s})')
 # Source triangle markers at 12/6 and lavender dots between sectors.
 for i in range(6):
  if i%3==0:
   q=centered_mask(p,'registration',240,25 if i==0 else 455,28,18,C(0))
   q.set('angle',str(i*60))
  else:circle(draw(p),*pos(i*60,214),3.3,C(2))
def chapter(p,aod):
 ink=C(5 if aod else 0);ice=C(6 if aod else 1);iris=C(7 if aod else 2)
 d=draw(p)
 if aod:
  for i in range(6):line(d,*pos(i*60,207),*pos(i*60,217),C(3),2.5)
 else:register(p)
 # Source layering: circle highlight, then label, major/minor ticks.
 if not aod:
  hl_anim=cond(p,'[MINUTE] == 0 && [SECOND] == 0')
  hl_stat=cond(p,'[MINUTE] != 0 || [SECOND] != 0')
 for i in range(12):
  a=hour(i);x,y=pos(a,179)
  if aod:
   q=cond(p,f'[HOUR_1_12] == {i+1}');circle(draw(q),x,y,16,ice,2)
   centered_mask(p,f'hour_{i+1}',x,y,28,24,ink)
  else:
   q=smooth('[MILLISECOND]/1000',.1,.5)
   weight=f'({previous_h()} == {i+1} ? 1-{q} : 0)+([HOUR_1_12] == {i+1} ? {q} : 0)'
   gg=group(hl_anim);opacity(gg,weight);circle(draw(gg),x,y,16,ice)
   circle(draw(cond(hl_stat,f'[HOUR_1_12] == {i+1}')),x,y,16,ice)
   centered_mask(p,f'hour_{i+1}',x,y,28,24,ink)
   gg=group(hl_anim);opacity(gg,weight);centered_mask(gg,f'hour_{i+1}',x,y,28,24,'#101320')
   centered_mask(cond(hl_stat,f'[HOUR_1_12] == {i+1}'),f'hour_{i+1}',x,y,28,24,'#101320')
  pd=draw(p);line(pd,*pos(a,143),*pos(a,156),ice,3.6-int(aod))
  if i<11 and not aod:
   for j in range(1,5):line(pd,*pos(hour(i+j/5),148),*pos(hour(i+j/5),155),C(3),2.55)
 pd=draw(p)
 for i in range(61):
  a=minute(i)
  if i%10==0:centered_mask(p,f'minute_{i:02}',*pos(a,178),32,24,ink)
  elif i%5==0:circle(pd,*pos(a,178),3.2-int(aod),iris)
  line(pd,*pos(a,142 if i%5==0 else 148+int(aod)*2),*pos(a,156),iris if i%5==0 else C(8 if aod else 3),3.6-int(aod) if i%5==0 else 2.55-.7*int(aod))
 if aod:
  pointer(p,upper_angle(True),-51,ice,True,True);pointer(p,lower_angle(True),51,iris,False,True)
  digital(p,'[HOUR_1_12]','[MINUTE]',200,None,'#BBC3CC')
 else:
  pointer(cond(p,'[MINUTE] == 0 && [SECOND] == 0'),upper_angle(False),-51,ice,True,False)
  pointer(cond(p,'[MINUTE] != 0 || [SECOND] != 0'),upper_angle(True),-51,ice,True,False)
  pointer(cond(p,'[SECOND] == 0 || [SECOND] == 59'),lower_angle(False),51,iris,False,False)
  pointer(cond(p,'[SECOND] != 0 && [SECOND] != 59'),lower_angle(True),51,iris,False,False)
  swap_g=cond(p,'[SECOND] == 0')
  swap=smooth('[MILLISECOND]/1000',0,.24)
  digital(cond(swap_g,f'{swap}<1.0'),previous_h(),prev_m(),f'200-6*{swap}',f'1-{swap}',C(0))
  digital(swap_g,'[HOUR_1_12]','[MINUTE]',f'200+6*(1-{swap})',swap,C(0))
  digital(cond(p,'[SECOND] != 0'),'[HOUR_1_12]','[MINUTE]',200,None,C(0))
 # Date/time is deliberately the original English uppercase calendar.
 weekday='(([DAY_OF_WEEK]+5)%7+1)'  # Sunday=1 in WFF, convert to Monday-first.
 for i,q in cases(p,weekday,range(1,8)).items():centered_mask(q,f'day_{i}',73,221,56,24,iris)
 if not aod:rect(draw(p),49,240,48,34,17,iris)
 for i,q in cases(p,'[DAY]',range(1,32)).items():centered_mask(q,f'date_{i}',73,257,40,28,iris if aod else '#050712')
 if not aod:
  # Concept is Monday-first; WFF is Sunday-first.
  d=draw(p)
  for i in range(7):
   x,y=pos(284-i*28/6,124);circle(d,x,y,2.35,C(3));circle(draw(cond(p,f'{weekday} == {i+1}')),x,y,4.3,C(2))
 weather(p,aod)
def provider(scene):
 slot=N(scene,'ComplicationSlot',slotId='1',name='WeatherReplacement',displayName='provider',x=354,y=196,width=86,height=88,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
 N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
 N(slot,'BoundingRoundBox',x=0,y=0,width=86,height=88,cornerRadius=15)
 def backing(q):
  pd=N(q,'PartDraw',x=0,y=0,width=86,height=88)
  bg=N(pd,'Rectangle',x=0,y=0,width=86,height=88);N(bg,'Fill',color='#000000')
 def text(q,expression,x,y,w,h,ink,size=19):
  pt=N(q,'PartText',x=x,y=y,width=w,height=h)
  t=N(pt,'Text',align='CENTER',maxLines=1,ellipsis='TRUE')
  f=N(t,'Font',family='SYNC_TO_DEVICE',size=size,color=ink)
  tpl=N(f,'Template');tpl.text='%s';N(tpl,'Parameter',expression=expression)
 def actual_icon(parent,aod,x,y,w,h,ink,only=False):
  active='[COMPLICATION.MONOCHROMATIC_IMAGE]';ambient='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]'
  if aod:image(cond(parent,f'{ambient} != ""'),ambient,x,y,w,h,ink)
  pred=f'{active} != ""' if not aod else f'{ambient} == "" && {active} != ""'
  image(cond(parent,pred),active,x,y,w,h,ink)
 for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE'):
  provider=N(slot,'Complication',type=typ)
  for aod in (False,True):
   g=group(provider,name=f'{typ}_{aod}',w=86,h=88,alpha=0 if aod else 255)
   N(g,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0)
   backing(g)
   ink=C(3 if aod else 0);accent=C(3 if aod else 1)
   active='[COMPLICATION.MONOCHROMATIC_IMAGE]';ambient='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]'
   if typ=='MONOCHROMATIC_IMAGE':
    actual_icon(g,aod,28,29,30,30,accent)
    continue
   actual_icon(g,aod,33,14,20,20,accent)
   noicon=f'{active} == ""' if not aod else f'{ambient} == "" && {active} == ""'
   text(cond(g,f'{noicon} && [COMPLICATION.TITLE] != ""'),'[COMPLICATION.TITLE]',13,9,68,30,accent,14)
   value='[COMPLICATION.TEXT]'
   if typ=='RANGED_VALUE':
    value='[COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'
    if not aod:
     pd=N(g,'PartDraw',x=0,y=0,width=86,height=88)
     line1=N(pd,'Line',startX=9,startY=23,endX=9,endY=67);N(line1,'Stroke',color=C(4),thickness=3,cap='ROUND')
     r=N(g,'Condition');ex=N(r,'Expressions')
     N(ex,'Expression',name='rangeValid').text='[COMPLICATION.RANGED_VALUE_MAX] > [COMPLICATION.RANGED_VALUE_MIN]'
     q=N(r,'Compare',expression='rangeValid');pd=N(q,'PartDraw',x=0,y=0,width=86,height=88)
     li=N(pd,'Line',startX=9,startY=67,endX=9,endY=67);N(li,'Stroke',color=C(1),thickness=3,cap='ROUND')
     tr(li,'endY','67-44*clamp(([COMPLICATION.RANGED_VALUE_VALUE]-[COMPLICATION.RANGED_VALUE_MIN])/clamp([COMPLICATION.RANGED_VALUE_MAX]-[COMPLICATION.RANGED_VALUE_MIN],0.0001,1000000000),0,1)')
   text(g,value,13,35,68,31,ink,20)
 N(slot,'Complication',type='EMPTY')
def emit_xml(out):
 global GROUP_COUNT
 GROUP_COUNT=0
 w=ET.Element('WatchFace',width='480',height='480')
 N(w,'Metadata',key='CLOCK_TYPE',value='ANALOG');N(w,'Metadata',key='PREVIEW_TIME',value='16:40:18')
 c=N(w,'UserConfigurations');c=N(c,'ColorConfiguration',id='palette',displayName='palette',defaultValue='glacier')
 for palette in PALS:N(c,'ColorOption',id=palette[0],displayName=palette[0],colors=' '.join(colors(palette)[:5]))
 scene=N(w,'Scene',backgroundColor='#000000');chapter(mode(scene,'Active',False),False);chapter(mode(scene,'Ambient',True),True);provider(scene)
 normalize_tree(w);ET.indent(w,space='  ');path=out/'res/raw/watchface.xml';path.parent.mkdir(parents=True,exist_ok=True);ET.ElementTree(w).write(path,encoding='utf-8',xml_declaration=True)
 strings=ET.Element('resources')
 for key,value in [('app_name','Carry'),('palette','Color palette'),('glacier','Glacier'),('ivory','Ivory'),('mono','Mono'),('provider','Weather / custom data')]+ [('sage', 'Sage'), ('dusk', 'Dusk'), ('coral', 'Coral'), ('deepsea', 'Deep sea')]:N(strings,'string',name=key).text=value
 ET.indent(strings,space='  ');path=out/'res/values/strings.xml';path.parent.mkdir(parents=True,exist_ok=True);ET.ElementTree(strings).write(path,encoding='utf-8',xml_declaration=True)
def raster(body,w,h,dest,tmp,mask=True):
 p=tmp/(dest.stem+'.svg')
 p.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*2}" height="{h*2}" viewBox="0 0 {w} {h}">{body}</svg>')
 subprocess.run(['inkscape',str(p),f'--export-filename={dest}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 if mask:
  with Image.open(dest) as im:
   alpha=im.convert('RGBA').getchannel('A');rgba=Image.new('RGBA',im.size,(255,255,255,0));rgba.putalpha(alpha)
  rgba.save(dest,optimize=True)
def original_svg(state,size=480):
 cmd=['node',str(ROOT/'source/original-svg.cjs'),json.dumps(state),str(size)]
 return subprocess.check_output(cmd,text=True)
def gen_assets(out):
 d=out/'res/drawable-nodpi';d.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='carry-mask-') as t:
  tmp=Path(t)
  for prefix,face,h,chars in [('time','lens',48,'0123456789:'),('temp','small',20,'0123456789-°')]:
   for ch in chars:
    w,z,body=cropped_body(ch,face,h);raster(body,w,z,d/(resource(ch,prefix)+'.png'),tmp)
  for kind,seq,face,h,track,limit,w,z in [
   ('hour',[(str(i),str(i)) for i in range(1,13)],'index',16.4,-20,23,28,24),
   ('minute',[(f'{i:02}',f'{i:02}') for i in range(0,61,10)],'code',16.4,-40,500,32,24),
   ('day',[(str(i),name) for i,name in enumerate(WEEK,1)],'small',15,0,50,56,24),
   ('date',[(str(i),str(i)) for i in range(1,32)],'index',19,-14,35,40,28),
   ('temp',[('unknown','--')],'small',20,0,52,56,30),
  ]:
   for key,s in seq:raster(label_body(s,w/2,z/2,h,face,track,limit),w,z,d/f'{kind}_{key}.png',tmp)
  # Original marker shape, with the center cut-out truly transparent.
  # Inkscape mask luminance may depend on renderer; use explicit hole via
  # even-odd path and retain exact authored outline.
  marker='<g transform="translate(-226 -16)"><path d="M232 19H248Q250 19 248 22L242 30Q240 32 238 30L232 22Q230 19 232 19Z M237.35 23A2.65 2.65 0 1 0 242.65 23A2.65 2.65 0 1 0 237.35 23Z" fill="#fff" fill-rule="evenodd"/></g>'
  raster(marker,28,18,d/'registration.png',tmp)
  for name,layers in WEATHER.items():
   for i,body in enumerate(layers):
    if body:raster('<g transform="translate(20 24) scale(1.34)">'+body+'</g>',40,48,d/f'wx_{name}_{i}.png',tmp)
  # Picker matches the approved original concept fixture. It is not live data
  # and is not part of the runtime dial.
  svg=tmp/'picker.svg';svg.write_text(original_svg(dict(time=60018,day=11,weekday=2,temperature=19,low=14,high=25),480))
  subprocess.run(['inkscape',str(svg),f'--export-filename={d/"preview.png"}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def main():
 a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=ROOT);a.add_argument('--assets',action='store_true');a.add_argument('--xml',action='store_true');args=a.parse_args()
 if not args.assets and not args.xml:a.error('Choose --assets and/or --xml')
 if args.assets:gen_assets(args.out)
 if args.xml:emit_xml(args.out)
if __name__=='__main__':main()
