#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Native WFF port of Pluck. Angles and all motion derive from studio.cjs."""
from pathlib import Path
import math,xml.etree.ElementTree as E
P=Path(__file__).resolve().parents[1]
TAU=math.tau
def N(p,t,**kw):return E.SubElement(p,t,{k:str(v) for k,v in kw.items()})
def tr(p,k,v):N(p,'Transform',target=k,value=v)
def prop(p,k,v):
 if isinstance(v,str):tr(p,k,v)
 else:p.set(k,str(v))
def group(p,n,**kw):return N(p,'Group',name=n,x=0,y=0,width=480,height=480,**kw)
def pd(p,name,w=480,h=480):return N(p,'PartDraw',name=name,x=0,y=0,width=w,height=h)
def line(p,n,x,y,u,v,c,w,cap='BUTT',bw=480,bh=480):
 a=N(pd(p,n,bw,bh),'Line',startX=0,startY=0,endX=0,endY=0)
 for k,z in [('startX',x),('startY',y),('endX',u),('endY',v)]:prop(a,k,z)
 s=N(a,'Stroke',color=c,thickness=1,cap=cap)
 prop(s,'thickness',w)
 return a
def disc(p,n,x,y,r,c,stroke=0):
 a=N(pd(p,n),'Ellipse',x=0,y=0,width=2*r,height=2*r)
 prop(a,'x',f'({x})-{r}' if isinstance(x,str) else x-r)
 prop(a,'y',f'({y})-{r}' if isinstance(y,str) else y-r)
 N(a,'Stroke',color=c,thickness=stroke) if stroke else N(a,'Fill',color=c)
 return a
def color(n):return f'[CONFIGURATION.palette.{n}]'
def img(p,n,r,x,y,w,h,c=None):
 a=N(p,'PartImage',name=n,x=x,y=y,width=w,height=h,**({'tintColor':c} if c else {}));N(a,'Image',resource=r);return a
def conditional(p,n,expr):
 a=N(p,'Condition');N(N(a,'Expressions'),'Expression',name=n).text=expr
 return N(a,'Compare',expression=n)
def select(p,name,expr,values,x,y,w,h,c):
 g=group(p,name);a=N(g,'Condition');es=N(a,'Expressions')
 for i,res in values:N(es,'Expression',name=f'f{i}').text=f'({expr}) == {i}'
 for i,res in values:img(N(a,'Compare',expression=f'f{i}'),'Mask',res,x,y,w,h,c)
 return g
def ref(name):return '[REFERENCE.'+name+']'
def ramp(q,a,b):
 t=f'clamp((({q})-({a}))/(({b})-({a})),0,1)'
 return f'({t}*{t}*(3-2*{t}))'
def length(i):return 30+62*(.5+.5*math.cos(TAU*i/10))
def modulo(e,n):return f'((({e})+{n*2})%{n})'
root=E.Element('WatchFace',width='480',height='480')
N(root,'Metadata',key='CLOCK_TYPE',value='ANALOG')
N(root,'Metadata',key='PREVIEW_TIME',value='10:09:19')
config=N(N(root,'UserConfigurations'),'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
palettes={'original':'#F4F4EE #626368 #FF4919 #FF6235 #BABABA',
          'frost':'#F4F4EE #596971 #39C5F3 #63C6EA #BABABA',
          'acid':'#F4F4EE #62685A #BBD65A #B9CD72 #BABABA',
          'mono':'#F4F4EE #626368 #A8AAA7 #B1B3B0 #BABABA'}
palettes.update({
    'orchid': '#F9F1FC #70647A #CD93FF #D9ABFF #C9BCCB',
    'mango': '#FFF5DF #716658 #F4B34D #FFC276 #C8BCA7',
    'emerald': '#EDFAF4 #526D64 #4FDEB0 #7DE6C3 #B1C5BC',
})
for n,c in palettes.items():N(config,'ColorOption',id=n,displayName=n,colors=c)
scene=N(root,'Scene',backgroundColor='#000000')
for ambient in (False,True):
 pre='a' if ambient else 'l'
 calc=group(scene,'AmbientMath' if ambient else 'LiveMath')
 def put(n,e):
  node=line(calc,pre+n,0,0,0,0,'#00000000',1,bw=1,bh=1)
  tr(node,'startX',e)
  N(node,'Reference',name=pre+n,source='startX',defaultValue=0)
  return q(n)
 def q(n):return ref(pre+n)
 if not ambient:put('sec','[SECOND]+[MILLISECOND]/1000')
 # Minute/hour hands & calendar margins move ~0.004 px/frame; run them at 1 Hz.
 put('minute','[MINUTE]'+('' if ambient else '+[SECOND]/60'))
 put('hour',f'(([HOUR_0_23]%12)+{q("minute")}/60)*{TAU}/12')
 put('long',f'{q("minute")}*{TAU}/60')
 put('sep',f'acos(clamp(cos({q("hour")}-{q("long")}),-1,1))')
 put('open',f'1-{ramp(q("sep"),0,.72)}')
 # Four real calendar sectors; first clear one wins, else maximum margin.
 for i,angle in enumerate([math.pi,0,math.pi/2,math.pi*1.5]):
  horizontal=i<2
  hm=put(f'hmargin{i}',f'acos(clamp(cos({q("hour")}-{angle}),-1,1))-{1.26 if horizontal else 1.15}')
  mm=put(f'mmargin{i}',f'acos(clamp(cos({q("long")}-{angle}),-1,1))-{.87 if horizontal else .73}')
  put(f'margin{i}',f'{hm} < {mm} ? {hm} : {mm}')
 # Ties resolved in the source's original priority order.
 best=[f'({" && ".join(q(f"margin{i}")+" >= "+q(f"margin{j}") for j in range(4) if i!=j)})' for i in range(3)]
 put('site',f'{q("margin0")} > 0 ? 0 : ({q("margin1")} > 0 ? 1 : ({q("margin2")} > 0 ? 2 : ({q("margin3")} > 0 ? 3 : ({best[0]} ? 0 : ({best[1]} ? 1 : ({best[2]} ? 2 : 3))))))')
 # Each of the six previous/current reeds plus the upcoming loaded reed.
 # Only offsets -1, 0, 1 ever have age < 1.26 (nonzero deflection).
 # Offsets -5..-2 are always straight; skip their 16-segment quadrature completely.
 if not ambient:
  for off in range(-5,2):
   k='r'+str(off+5)
   put(k+'idx',modulo(f'[SECOND]+({off})',60))
   i=q(k+'idx')
   put(k+'age',f'{q("sec")}-[SECOND]-({off})')
   age=q(k+'age')
   put(k+'len',f'61+31*cos({TAU}*{i}/10)')
   L=q(k+'len')
   put(k+'amp',f'{i}%5 == 0 ? 11.5 : 10.2')
   A=q(k+'amp')
   put(k+'duration',f'{A}/(207*{TAU}/60)')
   D=q(k+'duration')
   put(k+'glow',f'{age}<0 ? {ramp(age,"-"+D,0)} : exp(-0.81*{age})*(1-{ramp(age,4,5)})')
   put(k+'y0',f'33+{L}')
   if off>=-1:
    put(k+'w',f'{TAU}*(3.9+4.8*(92-{L})/62)')
    W=q(k+'w')
    put(k+'damping',f'4.1+0.52*4.8*(92-{L})/62')
    B=q(k+'damping')
    put(k+'deflection',f'{A}*({age}<0 ? clamp(1+{age}/{D},0,1) : exp(-{B}*{age})*(cos({W}*{age})+{B}/{W}*sin({W}*{age}))*(1-{ramp(age,.94,1.26)}))')
    # Flat closed-form midpoint integral (max error 0.000px x, 0.028px y vs 6-seg quadrature).
    put(k+'d2',f'{q(k+"deflection")}*{q(k+"deflection")}/{L}')
    put(k+'d4',f'{q(k+"d2")}*{q(k+"d2")}/{L}')
  # Hoist Plectrum lift selector index once per tick (was re-evaluated 57 times).
  pf=f'({q("sec")}%1)'
  put('pick_idx',f'round(56*{ramp(pf,0,.055)}*(1-{ramp(pf,.23,.47)}))')
 g=group(scene,'Ambient' if ambient else 'Active',alpha=0 if ambient else 255)
 N(g,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
 harp=group(g,'Harp')
 for i in range(60):
  major=i%5==0; L=length(i)
  b=group(harp,f'Reed_{i}',angle=i*6)
  if not ambient:
   # Exactly the seven native moving reed positions are excluded (1 Hz integer test).
   tr(b,'alpha',f'{modulo(f"[SECOND]-{i}",60)} <= 5 || {modulo(f"[SECOND]-{i}",60)} == 59 ? 0 : 255')
  line(b,'Straight',240,33+L*(.86 if major else .58) if ambient else 33+L,240,33,
       ("#B9B9B6" if major else "#55565A") if ambient else color(0 if major else 1),
       (4.5 if major else 2.2) if ambient else (10 if major else 6.8))
 if not ambient:
  NSEG=6
  c1=[sum(1.5*((m+.5)/NSEG)*(2-(m+.5)/NSEG) for m in range(j))/NSEG for j in range(NSEG+1)]
  c2=[sum((1.5*((m+.5)/NSEG)*(2-(m+.5)/NSEG))**2 for m in range(j))/(2*NSEG) for j in range(NSEG+1)]
  c4=[sum((1.5*((m+.5)/NSEG)*(2-(m+.5)/NSEG))**4 for m in range(j))/(8*NSEG) for j in range(NSEG+1)]
  dynamic=group(harp,'DynamicReeds')
  for off in range(-5,2):
   k='r'+str(off+5)
   b=group(dynamic,f'Moving_{off+5}')
   tr(b,'angle',f'{q(k+"idx")}*6')
   w=f'{q(k+"idx")}%5 == 0 ? 10 : 6.8'
   # Tight bounding boxes avoid 480x480 saveLayers on Glow alpha transforms.
   bx,by,bw,bh=(230,28,20,104) if off<-1 else (218,28,44,104)
   lx0=240-bx
   # Draw either Major OR Minor via Condition (never both).
   bc=N(b,'Condition');bes=N(bc,'Expressions')
   N(bes,'Expression',name='is_major').text=f'{q(k+"idx")}%5 == 0'
   major_b=N(N(bc,'Compare',expression='is_major'),'Group',name='Major',x=bx,y=by,width=bw,height=bh)
   minor_b=N(N(bc,'Default'),'Group',name='Minor',x=bx,y=by,width=bw,height=bh)
   glow_b=N(b,'Group',name='Glow',x=bx,y=by,width=bw,height=bh);tr(glow_b,'alpha',f'round(clamp({q(k+"glow")},0,1)*255)')
   L=q(k+'len');defl=q(k+'deflection');d2=q(k+'d2');d4=q(k+'d4')
   ly0=f'{q(k+"y0")}-{by}'
   for target_g,ci in [(major_b,0),(minor_b,1),(glow_b,2)]:
    if off<-1:
     line(target_g,'Straight',lx0,ly0,lx0,33-by,color(ci),w,bw=bw,bh=bh)
    else:
     bent=N(conditional(target_g,'bent',f'abs({defl}) > 0.00001'),'Group',name='Curved',x=0,y=0,width=bw,height=bh)
     line(conditional(target_g,'straight',f'abs({defl}) <= 0.00001'),'Straight',lx0,ly0,lx0,33-by,color(ci),w,bw=bw,bh=bh)
     for j in range(NSEG):
      def pt(idx):
       x_e=f'{lx0}+{c1[idx]:.6f}*{defl}' if idx>0 else lx0
       f_y=1.0-idx/NSEG
       y_e=f'5+{f_y:.6f}*{L}+{c2[idx]:.6f}*{d2}+{c4[idx]:.6f}*{d4}' if idx>0 else ly0
       return x_e,y_e
      xs0,ys0=pt(j);xs1,ys1=pt(j+1)
      line(bent,f'Segment_{j}',xs0,ys0,xs1,ys1,color(ci),w,cap='SQUARE' if 0<j<NSEG-1 else 'BUTT',bw=bw,bh=bh)
 cal=group(g,'Calendar')
 # Horizontal calendar, one selector at top or bottom, no hard-coded date.
 hgroup=group(conditional(cal,'horizontal',f'{q("site")} < 2'),'Horizontal')
 tr(hgroup,'y',f'{q("site")} == 0 ? 79 : -79')
 select(hgroup,'DateStamp','([DAY_OF_WEEK]-1)*31+[DAY]',[(i*31+d,f'pluck_calendar_{i+1}_{d}') for i in range(7) for d in range(1,32)],164,226,152,28,color(4 if ambient else 0))
 side=group(conditional(cal,'side',f'{q("site")} >= 2'),'Side')
 tr(side,'x',f'{q("site")} == 2 ? 79 : -79')
 select(side,'Weekday','[DAY_OF_WEEK]',[(i,f'pluck_week_{i}') for i in range(1,8)],190,213,100,24,color(4 if ambient else 0))
 select(side,'Day','[DAY]',[(i,f'pluck_day_{i}') for i in range(1,32)],200,237,80,30,color(4 if ambient else 0))
 hs=group(g,'HourHand')
 tr(hs,'angle',f'{q("hour")}*180/{math.pi}')
 for side in ('l','r'):
  jaw=group(hs,'Jaw_'+side)
  tr(jaw,'angle',f'{q("open")}*{(-1 if side=="l" else 1)*.18*180/math.pi}')
  for role in ('base','color'):
   img(jaw,'Jaw_'+role,f'pluck_jaw_{side}_{"a" if ambient else "i"}_{role}',204,121,72,140,color(3 if ambient else 2) if role=='color' else None)
  if not ambient:
   for i in range(2):
    for j in range(4):disc(jaw,f'Perforation_{i}_{j}',240+(-1 if side=='l' else 1)*(9+i*9),149+j*9.5,2.75,'#000000')
 ms=group(g,'MinuteHand')
 tr(ms,'angle',f'{q("long")}*180/{math.pi}')
 for role in ('base','color'):
  img(ms,'Minute_'+role,f'pluck_minute_{"a" if ambient else "i"}_{role}',220,68,40,181,color(0) if role=='color' else None)
 disc(g,'HubBack',240,240,26,'#000000')
 disc(g,'Hub',240,240,15,color(0),2 if ambient else 0)
 disc(g,'HubCore',240,240,5.7,'#000000')
 if not ambient:
  pick=group(g,'Plectrum')
  tr(pick,'angle',f'{q("sec")}*6')
  select(pick,'PickNose',q('pick_idx'),[(i,f'pluck_pick_{i}') for i in range(57)],219,4,42,48,color(2))
  disc(pick,'PickHole',240,18.5,5.2,'#000000')
# A deliberately default-empty, quiet optional provider in the upper-left
# interior; never occupies original calendar or reeds, is hidden near hands.
slot=N(scene,'ComplicationSlot',slotId='1',displayName='provider',x=154,y=169,width=52,height=22,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
N(slot,'BoundingRoundBox',x=0,y=0,width=52,height=22,cornerRadius=11)
N(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
# Angular clearance includes the full fork width, minute stroke and slot box.
angle=7*math.pi/4
clear=f'acos(clamp(cos({ref("lhour")}-{angle}),-1,1)) > 0.94 && acos(clamp(cos({ref("llong")}-{angle}),-1,1)) > 0.62 && {ref("lsite")} != 1'
for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY'):
 cp=N(slot,'Complication',type=typ)
 if typ=='EMPTY':continue
 b=conditional(cp,'clear',clear)
 body=N(b,'Group',name='OptionalProvider',x=0,y=0,width=52,height=22)
 if typ=='MONOCHROMATIC_IMAGE':img(body,'ProviderImage','[COMPLICATION.MONOCHROMATIC_IMAGE]',16,1,20,20,color(0))
 else:
  p=N(body,'PartText',x=0,y=0,width=52,height=22)
  t=N(p,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
  f=N(t,'Font',family='SYNC_TO_DEVICE',size=14,color=color(0))
  N(N(f,'Template'),'Parameter',expression='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else 'textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')
  f.find('Template').text='%s'
E.indent(root)
(P/'res/raw/watchface.xml').write_text(E.tostring(root,encoding='unicode'))
