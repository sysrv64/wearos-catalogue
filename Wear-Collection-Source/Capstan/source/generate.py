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
def pd(p,w=480,h=480,**attrs):return N(p,'PartDraw',x=0,y=0,width=w,height=h,**attrs)
def prop(p,k,v):
 if isinstance(v,str):tr(p,k,v)
 else:p.set(k,str(v))
def line(p,x,y,u,v,c,w,cap='BUTT',name=None,bw=480,bh=480):
 q=pd(p,bw,bh,**({'name':name} if name else {}));a=N(q,'Line',startX=0,startY=0,endX=1,endY=1)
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
 calc=group(scene,'AmbientMath' if ambient else 'LiveMath',alpha=0 if ambient else 255)
 N(calc,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
 def put(n,e):
  node=line(calc,0,0,0,0,'#00000000',1,bw=1,bh=1)
  tr(node,'startX',e);N(node,'Reference',name=prefix+n,source='startX',defaultValue=0)
  return R(prefix+n)
 def q(n):return R(prefix+n)
 # Update wheel/convex-hull geometry every 5s (moves ~1.25 px max) so Samsung DWF
 # doesn't thrash on the hull graph; SecondsBead glides smoothly at 60 FPS below.
 put('m','[MINUTE]'+('' if ambient else '+floor([SECOND]/5)*5/60'))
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
 # Eliminate the exponential s0..s3*/total/lastp/lastarc/phase/dot60* DAG
 # (was 55.1M unmemoized Reference expansions!). Dispatch once on route (0..3).
 route_meta=[]
 if not ambient:
  for r_idx,route in enumerate(routes):
   n=len(route)
   arcs=[];segs=[]
   for k in range(n):
    u,v=route[k];nv,nw=route[(k+1)%n]
    arc_e=f'({mod(q(f"e{nv}{nw}p")+"-"+q(f"e{u}{v}p"))})*{radii[v]}'
    arcs.append(arc_e)
    segs.append(f'{q(f"e{u}{v}len")}+{arc_e}')
   ends=[put(f'r{r_idx}e{k}','+'.join(segs[:k+1])) for k in range(n-1)]
   tot=put(f'r{r_idx}tot','+'.join(segs))
   lu,lv=route[-1]
   ph_terms=segs[:n-1]+[q(f'e{lu}{lv}len'),f'76*({mod(q("b")+"-"+q(f"e{lu}{lv}p"))})']
   ph=put(f'r{r_idx}ph','+'.join(ph_terms))
   route_meta.append((route,ends,tot,ph))
 def route_switch(parent,name):
  cc=N(parent,'Condition');es=N(cc,'Expressions')
  for r_idx in range(3):N(es,'Expression',name=f'{name}_r{r_idx}').text=f'{q("route")} == {r_idx}'
  return [group(N(cc,'Default') if r_idx==3 else N(cc,'Compare',expression=f'{name}_r{r_idx}'),f'{name}_R{r_idx}') for r_idx in range(4)]
 g=group(scene,'Ambient' if ambient else 'Active',alpha=0 if ambient else 255)
 N(g,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
 # Stationary outer chapter batched into minimal PartDraws (was 72 full-screen PartDraws).
 ch_major=pd(g,name='ChapterMajor');ch_twelve=pd(g,name='ChapterTwelve')
 ch_minor=None if ambient else pd(g,name='ChapterMinor')
 for i in range(60):
  z=i*math.tau/60
  if i%5==0:
   target_pd=ch_twelve if i==0 else ch_major
   a=N(target_pd,'Line',startX=240+234*math.sin(z),startY=240-234*math.cos(z),endX=240+225*math.sin(z),endY=240-225*math.cos(z))
   N(a,'Stroke',color='#555557' if ambient else col(0),thickness=6 if i==0 else 3,cap='BUTT')
  elif not ambient:
   a=N(ch_minor,'Ellipse',x=240+230*math.cos(z)-1.55,y=240+230*math.sin(z)-1.55,width=3.1,height=3.1)
   N(a,'Fill',color='#777779')
 if not ambient:
  # Exact convex hull fill: wheel support circles, 4-route tangent quads, center triangle.
  fill=group(g,'BeltFill')
  for i,r in enumerate(radii):circle(fill,q(f'x{i}'),q(f'y{i}'),r,'#202022')
  fill_branches=route_switch(fill,'FillRoute')
  for r_idx,route in enumerate(routes):
   rg=fill_branches[r_idx]
   for u,v in route:
    ra,rb=radii[u],radii[v]
    s='left' if ra>=rb else 'right'
    mn=rb if s=='left' else ra
    P0=q(f'e{u}{v}p');L=q(f'e{u}{v}len')
    X=f'{q(f"x{u}")}+{ra}*cos({P0})';Y=f'{q(f"y{u}")}+{ra}*sin({P0})';a=f'deg({P0})+90'
    rectangle(rg,X,Y,L,mn,a,'#202022')
    if abs(ra-rb)>0:
     triangle(rg,f'{X}-{mn}*cos({P0})',f'{Y}-{mn}*sin({P0})',L,abs(ra-rb),a,s,'#202022')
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
 # Exact exposed contour dispatched once on route (0..3).
 belt=group(g,'BeltContour')
 belt_branches=route_switch(belt,'BeltRoute')
 c_edge='#383838' if ambient else '#444447';sw=1.4 if ambient else 2
 for r_idx,route in enumerate(routes):
  rg=belt_branches[r_idx];n=len(route)
  for k in range(n):
   u,v=route[k];nv,nw=route[(k+1)%n]
   p=q(f'e{u}{v}p');np_=q(f'e{nv}{nw}p');ra=radii[u];rb=radii[v]
   ax,ay,bx,by=q(f'x{u}'),q(f'y{u}'),q(f'x{v}'),q(f'y{v}')
   line(rg,f'{ax}+{ra}*cos({p})',f'{ay}+{ra}*sin({p})',f'{bx}+{rb}*cos({p})',f'{by}+{rb}*sin({p})',c_edge,sw)
   arc_len=f'({mod(np_+"-"+p)})*{rb}'
   ab=C(rg,f'arc_{r_idx}_{k}',f'{arc_len} > 0.000001')
   ar=N(pd(ab),'Arc',centerX=240,centerY=240,width=2*rb,height=2*rb,startAngle=0,endAngle=1)
   for fld,val in [('centerX',bx),('centerY',by),('startAngle',f'deg({p})+90'),('endAngle',f'deg({p}+{mod(np_+"-"+p)})+90')]:tr(ar,fld,val)
   N(ar,'Stroke',color=c_edge,thickness=sw,cap='BUTT')
 if not ambient:
  # Perforations & 1 Hz SecondsBead dispatched once on route (0..3).
  perf=group(g,'Perforations')
  perf_branches=route_switch(perf,'PerfRoute')
  for r_idx,(route,ends,tot,ph) in enumerate(route_meta):
   rg=perf_branches[r_idx];n=len(route)
   def emit_marker(parent,mark_idx,frac_expr,is_bead):
    d_expr=f'({ph}+({frac_expr})*{tot})%{tot}'
    cc=N(parent,'Condition');es=N(cc,'Expressions')
    for k in range(n-1):N(es,'Expression',name=f'e{k}').text=f'{d_expr}<{ends[k]}'
    for k in range(n):
     br=N(cc,'Default') if k==n-1 else N(cc,'Compare',expression=f'e{k}')
     u,v=route[k];ra=radii[u];rb=radii[v]
     prev_end='0' if k==0 else ends[k-1]
     loc=f'({d_expr}-{prev_end})'
     ln=q(f'e{u}{v}len');pn=q(f'e{u}{v}p')
     ax=q(f'x{u}');ay=q(f'y{u}');bx=q(f'x{v}');by=q(f'y{v}')
     theta=f'({pn}+clamp(({loc}-{ln})/{rb},0,{TAU}))'
     if is_bead:
      dp=N(br,'PartDraw',name=f'SecondsBead_{r_idx}_{k}',x=0,y=0,width=22,height=22)
      N(N(dp,'Ellipse',x=1,y=1,width=20,height=20),'Fill',color='#000000')
      N(N(dp,'Ellipse',x=3.8,y=3.8,width=14.4,height=14.4),'Fill',color=col(0))
      half=11
     else:
      r_dot=3.2 if mark_idx%5==0 else 2.5
      c_dot='#DEDEDB' if mark_idx%5==0 else '#777779'
      dp=N(br,'PartDraw',name=f'Mark_{r_idx}_{mark_idx}_{k}',x=0,y=0,width=8,height=8)
      N(N(dp,'Ellipse',x=f'{4-r_dot:.2f}',y=f'{4-r_dot:.2f}',width=f'{r_dot*2:.2f}',height=f'{r_dot*2:.2f}'),'Fill',color=c_dot)
      half=4
     tr(dp,'x',f'({loc}<{ln}?{ax}+({ra}-10)*cos({pn})-{loc}*sin({pn}):{bx}+({rb}-10)*cos({theta}))-{half}')
     tr(dp,'y',f'({loc}<{ln}?{ay}+({ra}-10)*sin({pn})+{loc}*cos({pn}):{by}+({rb}-10)*sin({theta}))-{half}')
   for mark in range(60):emit_marker(rg,mark,f'{mark}/60',False)
   emit_marker(rg,60,'[SECOND]/60',True)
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
