# SPDX-License-Identifier: GPL-3.0-or-later
"""Native WFF4 Capstan from original MIT concept (source/concept/studio.cjs).
Analytic convex circle hull, exact source path parameterization, native masks.
"""
from pathlib import Path
import math,sys,xml.etree.ElementTree as ET
P=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
TAU='6.283185307179586'; PI='3.141592653589793'
def N(p,t,**kw):return ET.SubElement(p,t,{k:str(v) for k,v in kw.items()})
def tr(p,k,v):N(p,'Transform',target=k,value=v)
def group(p,name,x=0,y=0,w=480,h=480,**attrs):return N(p,'Group',name=name,x=x,y=y,width=w,height=h,**attrs)
def pd(p,**attrs):return N(p,'PartDraw',x=0,y=0,width=480,height=480,**attrs)
def prop(p,k,v):
 if isinstance(v,str):tr(p,k,v)
 else:p.set(k,str(v))
def line(p,x,y,u,v,c,w,cap='BUTT',name=None):
 q=pd(p,**({'name':name} if name else {}));a=N(q,'Line',startX=0,startY=0,endX=1,endY=1)
 for k,v in [('startX',x),('startY',y),('endX',u),('endY',v)]:prop(a,k,v)
 N(a,'Stroke',color=c,thickness=w,cap=cap);return a
def circle(p,x,y,r,c,sw=0,name=None):
 q=pd(p,**({'name':name} if name else {}));a=N(q,'Ellipse',x=0,y=0,width=r*2,height=r*2)
 prop(a,'x',f'{x}-{r}' if isinstance(x,str) else x-r);prop(a,'y',f'{y}-{r}' if isinstance(y,str) else y-r)
 N(a,'Stroke',color=c,thickness=sw) if sw else N(a,'Fill',color=c)
 return a
def C(p,name,expr):
 c=N(p,'Condition'); aa=N(c,'Expressions');N(aa,'Expression',name=name).text=expr
 return N(c,'Compare',expression=name)
def image(p,resource,x,y,w,h,c=None,**a):
 q=N(p,'PartImage',x=x,y=y,width=w,height=h,**a,**({'tintColor':c} if c else {}))
 N(q,'Image',resource=resource);return q
def R(n):return '[REFERENCE.'+n+']'
def mod(expr):return f'(({expr})+{TAU}*2)%{TAU}'
def atan2(y,x,l):return f'(({y}) < 0 ? -acos(clamp(({x})/({l}),-1,1)) : acos(clamp(({x})/({l}),-1,1)))'
def sqrt2(x,y):return f'sqrt(pow(({x}),2)+pow(({y}),2))'
def lerp_choice(state,vs):
 return '('+' : '.join(f'{state} == {i} ? {v}' for i,v in enumerate(vs[:-1]))+' : '+str(vs[-1])+')'
root=ET.Element('WatchFace',width='480',height='480')
N(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL');N(root,'Metadata',key='PREVIEW_TIME',value='10:09:38')
configs=N(root,'UserConfigurations')
palette=N(configs,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
# Hour/minute, ambient figures, date, ambient date, belt fill, belt edge, AOD edge.
colors={
 'original':('Original','#F4F4EE #FF4919 #CCCAC8 #FF6B44 #88898B'),
 'cyan':('Frost','#F0F4FF #48BDDB #BAC5D6 #73BBD2 #8997A9'),
 'lime':('Phosphor','#F2F4E8 #C4D75B #C2C5B2 #B8C56C #90947E'),
 'mono':('Mono','#F4F4EE #B8B8B5 #C7C7C5 #9E9E9C #88898B')}
colors.update({
    'orchid': ('Orchid', '#F4EBF9 #D28CFF #D5C7DD #D19CF5 #918599'),
    'ember': ('Ember', '#FFF2E5 #FFB34D #DDD1C1 #FFC47E #A09687'),
    'ocean': ('Ocean', '#E6FBFB #45D9BC #BDDDDC #73D9CD #829E9D'),
})
for k,(label,cs) in colors.items():N(palette,'ColorOption',id=k,displayName=k,colors=cs)
def col(n):return f'[CONFIGURATION.palette.{n}]'
scene=N(root,'Scene',backgroundColor='#000000')
radii=[94,76,62];routes=[[(1,2),(2,0),(0,1)],[(1,0),(0,2),(2,1)],[(1,0),(0,2),(2,0),(0,1)],[(1,0),(0,1)]]
# No custom font runtime; the exact outline pairs are explicit resources.
def selector(p,name,expr,ids,w,h,x,y,tint):
 g=group(p,name,x,y,w,h);cc=N(g,'Condition');es=N(cc,'Expressions')
 for key,num in ids:N(es,'Expression',name=f'v{num}').text=f'({expr}) == {num}'
 for key,num in ids:image(N(cc,'Compare',expression=f'v{num}'),key,0,0,w,h,tint)
 return g
def two_digits(p,name,kind,expr,w,h,ambient,c):
 g=group(p,name,0,0,480,480);cw,ch=(58,68) if kind=='hour' else (44,52)
 d=95*w/185
 for i,e in enumerate([f'floor(({expr})/10)',f'({expr})%10']):
  nmax=(3 if kind=='hour' else 6) if i==0 else 10
  selector(g,f'{name}_{i}',e,[(f'cap_{kind}_{"outline" if ambient else "fill"}_{n}',n) for n in range(nmax)],cw,ch,round(240+(i-.5)*d-cw/2),round(240-ch/2),c)
 return g
def move(p,name,x,y):
 g=group(p,name)
 tr(g,'x',f'{x}-240');tr(g,'y',f'{y}-240');return g
def rectangle(p,x,y,L,H,angle,c):
 g=group(p,'BeltStrip',0,0,100,100,pivotX=0,pivotY=0)
 for k,v in [('x',x),('y',y),('scaleX',f'({L})/100'),('scaleY',f'({H})/100'),('angle',angle)]:tr(g,k,v)
 q=N(g,'PartDraw',x=0,y=0,width=100,height=100);N(N(q,'Rectangle',x=0,y=0,width=100,height=100),'Fill',color=c)
 return g
def triangle(p,x,y,L,H,angle,side,c):
 q=image(p,'cap_tri_'+side,0,0,100,100,c,pivotX=0,pivotY=0)
 for k,v in [('x',x),('y',y),('scaleX',f'({L})/100'),('scaleY',f'({H})/100'),('angle',angle)]:tr(q,k,v)
 return q
# Source WFF references are independent of view branches. Transparent line geometry
# carries the numeric transform and is never visible. Ambient math has no seconds.
for ambient in (False,True):
 prefix='a' if ambient else 'l'
 calc=group(scene,'AmbientMath' if ambient else 'LiveMath')
 def put(n,e):
  node=line(calc,0,0,0,0,'#00000000',1)
  tr(node,'startX',e);N(node,'Reference',name=prefix+n,source='startX',defaultValue=0)
  return R(prefix+n)
 def q(n):return R(prefix+n)
 put('m','[MINUTE]'+('' if ambient else '+([SECOND]+[MILLISECOND]/1000)/60'))
 put('a',f'(([HOUR_0_23]%12)+{q("m")}/60)*{TAU}/12-{PI}/2')
 put('b',f'{q("m")}*{TAU}/60-{PI}/2')
 put('sep',f'acos(clamp(cos({q("b")}-{q("a")}),-1,1))')
 put('ramp',f'clamp(({q("sep")}-1)/0.7,0,1)')
 put('reach',f'8+112*{q("ramp")}*{q("ramp")}*(3-2*{q("ramp")})')
 put('dist',f'-149*clamp(cos(({q("b")}-{q("a")})/2)*9,-1,1)')
 for i,(theta,r) in enumerate([(q('a'),q('reach')),(q('b'),'146'),(f'({q("a")}+{q("b")})/2',q('dist'))]):
  put(f'x{i}',f'240+cos({theta})*{r}');put(f'y{i}',f'240+sin({theta})*{r}')
 for i in range(3):
  for j in range(3):
   if i==j:continue
   key=f'e{i}{j}';k=3-i-j;ra,rb,rc=(radii[n] for n in (i,j,k))
   dx=f'{q(f"x{j}")}-{q(f"x{i}")}';dy=f'{q(f"y{j}")}-{q(f"y{i}")}'
   length=put(key+'d',sqrt2(dx,dy))
   safe=f'clamp({length},0.000001,1000)'
   p=put(key+'p',f'{atan2(dy,dx,safe)}-acos(clamp(({ra-rb})/({safe}),-1,1))')
   put(key+'len',f'sqrt(clamp(pow({length},2)-{(ra-rb)**2},0,1000000))')
   # Tolerance equivalent to original support test. Do not promote a false
   # tangent when two containing circles overlap numerically.
   put(key+'valid',f'({length} > {abs(ra-rb)} && ({q(f"x{k}")}-{q(f"x{i}")})*cos({p})+({q(f"y{k}")}-{q(f"y{i}")})*sin({p})+{rc} <= {ra}+0.00001) ? 1 : 0')
 put('route',f'{q("e12valid")} == 1 ? 0 : ({q("e02valid")} == 1 ? ({q("e21valid")} == 1 ? 1 : 2) : 3)')
 put('count',lerp_choice(q('route'),[3,3,4,2]))
 for i in range(4):
  eds=[route[i] if i<len(route) else route[-1] for route in routes]
  nexts=[route[(i+1)%len(route)] if i<len(route) else route[0] for route in routes]
  for label,vs in [('ax',[q(f'x{a}') for a,b in eds]),('ay',[q(f'y{a}') for a,b in eds]),('bx',[q(f'x{b}') for a,b in eds]),('by',[q(f'y{b}') for a,b in eds]),('ra',[radii[a] for a,b in eds]),('rb',[radii[b] for a,b in eds]),('p',[q(f'e{a}{b}p') for a,b in eds]),('length',[q(f'e{a}{b}len') for a,b in eds]),('nextp',[q(f'e{a}{b}p') for a,b in nexts])]:
   put(f's{i}{label}',lerp_choice(q('route'),vs))
  put(f's{i}arc',f'{q("count")} > {i} ? ({mod(q(f"s{i}nextp")+"-"+q(f"s{i}p"))})*{q(f"s{i}rb")} : 0')
  put(f's{i}len',f'{q("count")} > {i} ? {q(f"s{i}length")} : 0')
  put(f's{i}end',(q(f's{i-1}end')+'+' if i else '')+q(f's{i}len')+'+'+q(f's{i}arc'))
 total=put('total',q('s3end'))
 g=group(scene,'Ambient' if ambient else 'Active',alpha=0 if ambient else 255)
 N(g,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
 # Stationary outer chapter.
 for i in range(60):
  z=i*math.tau/60
  if i%5==0:line(g,240+234*math.sin(z),240-234*math.cos(z),240+225*math.sin(z),240-225*math.cos(z),'#555557' if ambient else col(0),6 if i==0 else 3)
  elif not ambient:circle(g,240+230*math.cos(z),240+230*math.sin(z),1.55,'#777779')
 if not ambient:
  # Exact convex hull fill: union of supporting tangent quadrilaterals,
  # wheel support circles and triangle of wheel centres.
  fill=group(g,'BeltFill')
  for i,r in enumerate(radii):circle(fill,q(f'x{i}'),q(f'y{i}'),r,'#202022')
  for i in range(4):
   # Min/delta widths and side determined dynamically by actual edge radii.
   b=C(fill,f'fill_edge{i}',f'{q("count")} > {i}')
   v=group(b,f'FillEdge{i}')
   for s in ('left',) if i==3 else ('left','right'):
    sec=C(v,s,f'{q(f"s{i}ra")} {">=" if s=="left" else "<"} {q(f"s{i}rb")}')
    z=group(sec,'Strip_'+s)
    P0=q(f's{i}p');ra=q(f's{i}ra');rb=q(f's{i}rb');L=q(f's{i}len')
    mn=rb if s=='left' else ra
    X=f'{q(f"s{i}ax")}+{ra}*cos({P0})';Y=f'{q(f"s{i}ay")}+{ra}*sin({P0})';a=f'deg({P0})+90'
    rectangle(z,X,Y,L,mn,a,'#202022')
    triangle(z,f'{X}-{mn}*cos({P0})',f'{Y}-{mn}*sin({P0})',L,f'abs({ra}-{rb})',a,s,'#202022')
  center=group(fill,'CenterTriangle')
  # Split along longest side; orient perpendicular height inward positive.
  for i,j,k in [(0,1,2),(1,0,2),(0,2,1),(2,0,1),(1,2,0),(2,1,0)]:
   x,y,u,v,z,t=[q(f'{key}{n}') for n in (i,j,k) for key in ('x','y')]
   l=q(f'e{i}{j}d');dx=f'{u}-{x}';dy=f'{v}-{y}'
   tag=f'ct{i}{j}'
   theta=put(tag+'ang',atan2(dy,dx,f'clamp({l},.000001,1000)'))
   h=put(tag+'h',f'({z}-{x})*(-sin({theta}))+({t}-{y})*cos({theta})')
   proj=put(tag+'pr',f'clamp(({z}-{x})*cos({theta})+({t}-{y})*sin({theta}),0,{l})')
   other1=q(f'e{i}{k}d');other2=q(f'e{j}{k}d')
   b=C(center,tag,f'{l} >= {other1} && {l} >= {other2} && {h} > 0.00001')
   cg=group(b,'Positive_'+tag)
   triangle(cg,x,y,proj,h,f'deg({theta})','right','#202022')
   triangle(cg,f'{x}+{proj}*cos({theta})',f'{y}+{proj}*sin({theta})',f'{l}-{proj}',h,f'deg({theta})','left','#202022')
 # Exact exposed contour; no internal circles outlined.
 belt=group(g,'BeltContour')
 for i in range(4):
  b=C(belt,f'edge{i}',f'{q("count")} > {i}');z=group(b,f'Edge{i}')
  p=q(f's{i}p');ra=q(f's{i}ra');rb=q(f's{i}rb');c='#383838' if ambient else '#444447';sw=1.4 if ambient else 2
  ax,ay,bx,by=(q(f's{i}{s}') for s in ('ax','ay','bx','by'))
  line(z,f'{ax}+{ra}*cos({p})',f'{ay}+{ra}*sin({p})',f'{bx}+{rb}*cos({p})',f'{by}+{rb}*sin({p})',c,sw)
  # Arc bounding ellipse dynamic radius and position. WFF zero is 12 o'clock.
  ab=C(z,'nonzero_arc',f'{q(f"s{i}arc")} > 0.000001')
  ar=N(pd(ab),'Arc',centerX=240,centerY=240,width=1,height=1,startAngle=0,endAngle=1)
  for k,value in [('centerX',bx),('centerY',by),('width',f'2*{rb}'),('height',f'2*{rb}'),('startAngle',f'deg({p})+90'),('endAngle',f'deg({p}+{q(f"s{i}arc")}/{rb})+90')]:tr(ar,k,value)
  N(ar,'Stroke',color=c,thickness=sw,cap='BUTT')
 if not ambient:
  # Source phase: outward normal of minute wheel on final arc.
  lastp=put('lastp',f'{q("count")} == 2 ? {q("s1p")} : ({q("count")} == 3 ? {q("s2p")} : {q("s3p")})')
  lastarc=put('lastarc',f'{q("count")} == 2 ? {q("s1arc")} : ({q("count")} == 3 ? {q("s2arc")} : {q("s3arc")})')
  radial=q('b')
  phase=put('phase',f'{total}-{lastarc}+76*({mod(radial+"-"+lastp)})')
  perf=group(g,'Perforations')
  for mark in range(61):
   key=f'dot{mark}';fraction=f'{mark}/60' if mark<60 else '([SECOND]+[MILLISECOND]/1000)/60'
   d=put(key+'d',f'({phase}+({fraction})*{total})%{total}')
   idx=put(key+'i',f'{d} < {q("s0end")} ? 0 : ({d} < {q("s1end")} ? 1 : ({d} < {q("s2end")} ? 2 : 3))')
   def pick(field):return lerp_choice(idx,[q(f's{i}{field}') for i in range(4)])
   loc=put(key+'local',f'{d}-{lerp_choice(idx,[0,q("s0end"),q("s1end"),q("s2end")])}')
   ln=put(key+'len',pick('len'));pn=put(key+'p',pick('p'));rb=put(key+'rb',pick('rb'));ra=put(key+'ra',pick('ra'))
   theta=put(key+'theta',f'{pn}+clamp(({loc}-{ln})/{rb},0,{TAU})')
   xx=put(key+'x',f'{loc} < {ln} ? {pick("ax")}+({ra}-10)*cos({pn})-{loc}*sin({pn}) : {pick("bx")}+({rb}-10)*cos({theta})')
   yy=put(key+'y',f'{loc} < {ln} ? {pick("ay")}+({ra}-10)*sin({pn})+{loc}*cos({pn}) : {pick("by")}+({rb}-10)*sin({theta})')
   if mark<60:circle(perf,xx,yy,3.2 if mark%5==0 else 2.5,'#DEDEDB' if mark%5==0 else '#777779',name=f'Mark_{mark}')
   else:
    bead=group(g,'SecondsBead');circle(bead,xx,yy,10,'#000000');circle(bead,xx,yy,7.2,col(0))
 # Visible reading wheels retain source radii, display dimensions and order.
 for i,kind,r in [(0,'hour',72),(1,'minute',54),(2,'calendar',42)]:
  x,y=q(f'x{i}'),q(f'y{i}')
  wheel=move(g,kind.title()+'Wheel',x,y)
  if i==0:circle(wheel,240,240,r,'#747477' if ambient else col(0),1.8 if ambient else 0)
  elif i==1:circle(wheel,240,240,r,col(3) if ambient else col(1),2 if ambient else 0)
  elif not ambient:circle(wheel,240,240,r,'#000000')
  if i<2:
   two_digits(wheel,kind.title()+'Digits',kind,'[HOUR_0_23]' if i==0 else '[MINUTE]',111 if i==0 else 83,62 if i==0 else 46,ambient,col(2+i) if ambient else '#000000')
  else:
   selector(wheel,'Weekday','[DAY_OF_WEEK]',[(f'cap_week_{n}',n) for n in range(1,8)],60,20,210,213,col(4 if ambient else 0))
   selector(wheel,'Date','[DAY]',[(f'cap_date_{n}',n) for n in range(1,32)],72,34,204,234,col(4 if ambient else 0))
# Optional fixed editor slot, default EMPTY; only displays when wheel clearance
# is guaranteed. Original date is never replaced. Ambient is hidden.
slot=N(scene,'ComplicationSlot',slotId='1',displayName='provider',x=196,y=412,width=88,height=28,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
N(slot,'BoundingRoundBox',x=0,y=0,width=88,height=28,cornerRadius=14)
N(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
clear=' && '.join(sqrt2(R('lx'+str(i))+'-240',R('ly'+str(i))+'-426')+' > '+str(r+50) for i,r in enumerate((72,54,42)))
# Real provider text / image, only if configured and unobstructed.
for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY'):
 cp=N(slot,'Complication',type=typ)
 if typ=='EMPTY':continue
 b=C(cp,'clear',clear);body=group(b,'Provider',0,0,88,28)
 if typ=='MONOCHROMATIC_IMAGE':image(body,'[COMPLICATION.MONOCHROMATIC_IMAGE]',32,2,24,24,col(0))
 else:
  p=N(body,'PartText',x=0,y=0,width=88,height=28)
  t=N(p,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
  f=N(t,'Font',family='SYNC_TO_DEVICE',size=16,color=col(0))
  N(N(f,'Template'),'Parameter',expression='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else 'textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')
  f.find('Template').text='%s'
ET.indent(root)
(P/'res/raw/watchface.xml').write_text(ET.tostring(root,encoding='unicode'))
