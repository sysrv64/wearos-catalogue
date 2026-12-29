"""Loupe WFF4: source-faithful geometry, analytic live layout, actual system readings.
The original CJS with its own simulated preview is kept under source/concept.
"""
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
import math,json,sys,subprocess,copy
from collections import defaultdict
import xml.etree.ElementTree as ET
P=Path(sys.argv[1]).resolve();D=P/'res/drawable-nodpi'
D.mkdir(exist_ok=True)
# A native WFF ColorConfiguration supports at most five colors; Loupe
# has fourteen exact derived color roles. Retain its three preset list
# choices; one shared tree uses typed WFF4 color transforms for those roles.
def color_literal(s):
 return 'colorRgb('+','.join(str(int(s[k:k+2],16)) for k in (1,3,5))+')'
def color_value(v):
 if isinstance(v,tuple):
  a,b,c=(color_literal(x) for x in v)
  return f'([CONFIGURATION.palette]=="ivory" ? {b} : [CONFIGURATION.palette]=="mono" ? {c} : {a})'
 return color_literal(v)
def N(p,t,**a):
 colors={k:v for k,v in a.items() if k in ('color','tintColor','backgroundColor') and isinstance(v,tuple)}
 n=ET.SubElement(p,t,{k:str(v[0] if k in colors else v) for k,v in a.items()})
 for k,v in colors.items():tr(n,k,color_value(v))
 return n
def tr(p,k,v):
 # A live progress color replaces the palette-only default transform.
 for child in p.findall('Transform'):
  if child.get('target')==k:
   child.set('value',str(v));return child
 return N(p,'Transform',target=k,value=v)
def R(n):return '[REFERENCE.'+n+']'
def gap(a,b):return f'abs((({a})-({b})+900)%360-180)'
def clamp(v,a,b):return f'clamp({v},{a},{b})'
def smooth(a,b,z):
 t=f'clamp((({z})-{a})/({b-a}),0,1)'
 return f'({t}*{t}*(3-2*{t}))'
def pos(a,r,c=240):return f'{c}+{r}*sin(rad({a}))',f'{c}-{r}*cos(rad({a}))'
def posnum(a,r,c=240):return c+r*math.sin(math.radians(a)),c-r*math.cos(math.radians(a))
def group(p,name,x=0,y=0,w=480,h=480):return N(p,'Group',name=name,x=x,y=y,width=w,height=h)
def draw(p,w=480,h=480):return N(p,'PartDraw',x=0,y=0,width=w,height=h)
def line(p,x1,y1,x2,y2,col,width,alpha=None,w=480,h=480):
 pd=draw(p,w,h);a=N(pd,'Line',startX=0,startY=0,endX=1,endY=1)
 N(a,'Stroke',color=col,thickness=width,cap='ROUND')
 for k,v in [('startX',x1),('startY',y1),('endX',x2),('endY',y2)]:
  if isinstance(v,str):tr(a,k,v)
  else:a.set(k,str(v))
 if alpha:tr(pd,'alpha',f'round(255*clamp({alpha},0,1))')
 return a
def circ(p,x,y,r,col,stroke=None,w=480,h=480,alpha=None):
 pd=draw(p,w,h);q=N(pd,'Ellipse',x=x-r,y=y-r,width=2*r,height=2*r)
 if stroke:N(q,'Stroke',color=col,thickness=stroke)
 else:N(q,'Fill',color=col)
 if alpha:tr(pd,'alpha',f'round(255*clamp({alpha},0,1))')
 return q
def rect(p,x,y,w,h,r,col):
 q=N(draw(p),'RoundRectangle',x=x,y=y,width=w,height=h,cornerRadiusX=r,cornerRadiusY=r);N(q,'Fill',color=col);return q
def arc(p,x,y,r,start,end,col,width,alpha=None,w=480,h=480):
 pd=draw(p,w,h);a=N(pd,'Arc',centerX=x,centerY=y,width=2*r,height=2*r,startAngle=start,endAngle=end if not isinstance(end,str) else start);N(a,'Stroke',color=col,thickness=width,cap='ROUND')
 if isinstance(end,str):tr(a,'endAngle',end)
 if alpha:tr(pd,'alpha',f'round(255*clamp({alpha},0,1))')
 return a
def text(p,x,y,w,h,size,col,expression,face='small',style='value',alpha=None,angle=None,dx=None,dy=None):
 # concept label h is cap height; original font outlines use cap 1432/2048.
 q=N(p,'PartText',x=round(x),y=round(y),width=round(w),height=round(h))
 t=N(q,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
 f=N(t,'Font',family='SYNC_TO_DEVICE' if face=='system' else 'loupe_'+face,size=round(size*2048/1432,2),color=col)
 if isinstance(expression,tuple):
  fmt,*params=expression;a=N(f,'Template');a.text=fmt
  for param in params:N(a,'Parameter',expression=param)
 else:
  a=N(f,'Template');a.text='%s';N(a,'Parameter',expression=expression if style=='value' else json.dumps(expression))
 if alpha:tr(q,'alpha',f'round(255*clamp({alpha},0,1))')
 if angle:tr(q,'angle',angle)
 if dx:tr(q,'x',dx)
 if dy:tr(q,'y',dy)
 return q
def image(p,id,x,y,w,h,color=None):
 q=N(p,'PartImage',x=x,y=y,width=w,height=h,**({'tintColor':color} if color else {}));N(q,'Image',resource=id);return q
def cond(p,name,e):
 c=N(p,'Condition');a=N(c,'Expressions');N(a,'Expression',name=name).text=e;return N(c,'Compare',expression=name)
def ref(p,n,e):
 # The reference is stored in a small real transformable PartDraw and never
 # in an unbounded line's geometry. Draw over black, behind the dial.
 # All emitted values are nonnegative and <= 360, so angle can carry them.
 q=N(p,'PartDraw',x=239,y=239,width=2,height=2)
 v=N(q,'Ellipse',x=0,y=0,width=2,height=2);N(v,'Fill',color='#000000')
 tr(q,'angle',e);N(q,'Reference',name=n,source='angle',defaultValue=0)
def mix(a,b,t):
 if isinstance(a,tuple) or isinstance(b,tuple):
  return tuple(mix(x,y,t) for x,y in zip(a if isinstance(a,tuple) else (a,)*3,b if isinstance(b,tuple) else (b,)*3))
 return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02X}' for i in [1,3,5])
palettes={'glacier':['#F0F4FF','#B6E7FF','#B6B3FF','#8394CC','#333954'],'ivory':['#FFF6E4','#FFE4AC','#BADEFF','#A69FB9','#383344'],'mono':['#FFFFFF','#F1F5FF','#D3D7E5','#9BA3B4','#343944']}
W=ET.Element('WatchFace',width='480',height='480');N(W,'Metadata',key='CLOCK_TYPE',value='ANALOG');N(W,'Metadata',key='PREVIEW_TIME',value='10:09:54')
C=N(W,'UserConfigurations')
names={'palette':'Palette','glacier':'Glacier','ivory':'Ivory','mono':'Mono','seconds':'Seconds drum','sec_on':'Show seconds','sec_off':'Hide seconds','weather':'Weather','battery':'Battery','date':'Date','pulse':'Heart rate','steps':'Steps','none':'None','provider':'Optional provider'}
def config(id,default,opts,label):
 names[id]=label;c=N(C,'ListConfiguration',id=id,displayName=id,defaultValue=default)
 for v in opts:N(c,'ListOption',id=v,displayName=v)
# Keep original list IDs and meaningful preset choices.
config('palette','glacier',list(palettes),'Palette')
native_colors=[tuple(p[i] for p in palettes.values()) for i in range(5)]
config('seconds','sec_on',['sec_on','sec_off'],'Seconds drum')
for i,default in enumerate(['weather','battery','date','pulse']):config('instrument'+str(i+1),default,['weather','battery','date','pulse','steps','none'],f'Instrument {i+1}')
scene=N(W,'Scene',backgroundColor='#000000')
# Resting geometry is solved exactly with a small per-minute assignment plan.
# Compute only discrete sector rotation and wide-layout eligibility offline;
# coordinates, compact scaling, and animated collision bounds remain native.
# This removes large squared-cost transforms, deep chains, and 24-way
# trigonometric comparisons from the watch runtime.
calc=group(scene,'RestingLayout');N(calc,'Localization',locales='en_US',calendar='GREGORIAN')
ref(calc,'ha','[HOUR_0_11]*30');ref(calc,'ma','[MINUTE]*6')
def gapnum(a,b):return abs((a-b+900)%360-180)
def rotation_plan(h,m):
 span=(m-h+360)%360
 n=0 if span<72 else 1 if span<144 else 2 if span<=216 else 3 if span<=288 else 4
 cells=[]
 for i in range(4):
  a=(h+(span*(i+.5)/max(n,1) if i<n else span+(360-span)*(i-n+.5)/max(4-n,1)))%360
  z=max(0,min(1,(min(68*math.sin(math.radians(min(gapnum(a,h),90)))-11,68*math.sin(math.radians(min(gapnum(a,m),90)))-7))/38))
  cells.append((a,z))
 j=min(range(4),key=lambda j:sum(gapnum(a,(i-j)*90)**2 for i,(a,z) in enumerate(cells)))
 return j,cells[j:]+cells[:j]
plans=[rotation_plan((t//60)*30,(t%60)*6) for t in range(720)]
def table_test(keys,h='[HOUR_0_11]',m='[MINUTE]'):
 # Compact runs of minutes, grouped by hour. No large nested ternary chain.
 by_hour=defaultdict(list)
 for k in sorted(set(keys)):by_hour[k//60].append(k%60)
 terms=[]
 for hh,mm in sorted(by_hour.items()):
  runs=[]
  for n in mm:
   if runs and n==runs[-1][1]+1:runs[-1][1]=n
   else:runs.append([n,n])
  pred=' || '.join(f'{m}=={a}' if a==b else f'({m}>={a} && {m}<={b})' for a,b in runs)
  terms.append(f'({h}=={hh} && ({pred}))' if len(mm)<60 else f'({h}=={hh})')
 return '('+(' || '.join(terms) if terms else '0==1')+')'
def rotation_expr(prev=False):
 # At other seconds the old state equals live (same original geometry).
 select=lambda plan: (plans[(plan-1)%720] if prev else plans[plan])[0]
 return ''.join(f'{table_test(t for t in range(720) if select(t)==j)} ? {j} : ' for j in range(3))+'3'
def resting_refs(parent,prefix,h,m,previous=False):
 ha,ma=R(h),R(m)
 ref(parent,prefix+'span',f'({ma}-{ha}+360)%360');s=R(prefix+'span')
 ref(parent,prefix+'n',f'{s}<72 ? 0 : {s}<144 ? 1 : {s}<=216 ? 2 : {s}<=288 ? 3 : 4');n=R(prefix+'n')
 j=prefix+'j';ref(parent,j,rotation_expr(previous));j=R(j)
 for i in range(4):
  index=f'(({i}+{j})%4)'
  a=prefix+'angle'+str(i)
  ref(parent,a,f'({ha}+({index}<{n} ? {s}*({index}+.5)/clamp({n},1,4) : {s}+(360-{s})*({index}-{n}+.5)/clamp(4-{n},1,4)))%360')
  dx=f'(68*sin(rad(clamp({gap(R(a),ha)},0,90)))-11)/38'
  dm=f'(68*sin(rad(clamp({gap(R(a),ma)},0,90)))-7)/38'
  ref(parent,prefix+'size'+str(i),f'clamp(clamp({dx},0,1),0,clamp({dm},0,1))')
resting_refs(calc,'live','ha','ma')
# Every one of these references is only used by the interactive group.
motion=group(scene,'MotionLayout');N(motion,'Localization',locales='en_US',calendar='GREGORIAN')
N(motion,'Variant',mode='AMBIENT',target='alpha',value=0)
ref(motion,'oldha',f'({R("ha")}+360-([MINUTE]==0 ? 30 : 0))%360')
ref(motion,'oldma',f'({R("ma")}+354)%360')
ref(motion,'q',smooth(0,360,'[MILLISECOND]'))
ref(motion,'mq',f'[SECOND]==0 ? {R("q")} : 1')
ref(motion,'hmove',f'({R("ha")}+360-(1-{R("mq")})*([MINUTE]==0 ? 30 : 0))%360')
ref(motion,'mmove',f'({R("ma")}+360-(1-{R("mq")})*6)%360')
ref(motion,'drum',f'([SECOND]+59+{R("q")})%60')
resting_refs(motion,'old','oldha','oldma',True)
for i in range(4):
 a,b=R('liveangle'+str(i)),R('oldangle'+str(i));q=R('mq')
 ref(motion,'movingangle'+str(i),f'({a}+(({b}-{a}+900)%360-180)*(1-{q})+360)%360')
for i in range(4):
 a=R('movingangle'+str(i))
 # Match the old exact minimum of the linearized size and conservative
 # moving-ray / pair bounds. Clamping each ceiling to [0,1] is algebraically
 # identical to max(0,min(...)) and eliminates five chained intermediates.
 v=f'{R("livesize"+str(i))}+({R("oldsize"+str(i))}-{R("livesize"+str(i))})*(1-{R("mq")})'
 terms=[f'(68*sin(rad(clamp({gap(a,R("hmove"))},0,90)))-11)/38',f'(68*sin(rad(clamp({gap(a,R("mmove"))},0,90)))-7)/38']+[f'(68*sin(rad({gap(a,R("movingangle"+str(j)))}/2))-1)/38' for j in range(4) if j!=i]
 for t in terms:v=f'clamp({v},0,clamp({t},0,1))'
 ref(motion,'movingsize'+str(i),v)
# Offline eligibility table uses the exact same resting collision/angle
# inequalities as the previous source; evaluated at all 720 clock positions.
wide_plan=[]
for i in range(4):
 ww=[];dd=[]
 for t,(_,cells) in enumerate(plans):
  h=(t//60)*30;m=(t%60)*6;a,z=cells[i]
  dh=gapnum(a,h);dm=gapnum(a,m)
  weather=True;date=True
  for j,(b,bz) in enumerate(cells):
   if i==j:continue
   for delta,rr,margin in [(-40,93,15),(39,93,15),(0,62,28),(-30,92,7),(-15,92,7),(0,92,7),(15,92,7),(30,92,7)]:
    weather &= rr*rr+68*68-2*rr*68*math.cos(math.radians(a+delta-b)) > (margin+38*bz+1)**2
   nx,ny=posnum(b,68);dx,dy=posnum(a,72)
   date &= max(abs(nx-dx)-51,0)**2+max(abs(ny-dy)-18,0)**2 > (38*bz+1)**2
  if weather and dh>48 and dm>48 and gapnum(a,0)<12:ww.append(t)
  if date and dh>=68 and dm>=68 and gapnum(a,180)<14:dd.append(t)
 wide_plan.append((table_test(ww),table_test(dd)))
# icons use original source geometry as independent transparent SVG-derived assets.
def svg_icon(name,body):
 file=D/(name+'.svg');output=D/(name+'.png')
 file.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="-16 -16 32 32">'+body+'</svg>')
 subprocess.run(['inkscape',str(file),'--export-type=png','--export-filename='+str(output),'--export-background-opacity=0'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);file.unlink()
# Palette-independent exact vector paths rendered once as alpha masks.
svg_icon('battery_body','<rect x="-5" y="-7.2" width="10" height="15.5" rx="1.6" fill="white"/><rect x="-2.3" y="-9.2" width="4.6" height="3" rx=".6" fill="white"/>')
svg_icon('battery_bolt','<path d="M1 -6L-2.5 1H-.4L-1.1 6L2.8 -1H.6Z" fill="white"/>')
svg_icon('heart_mask','<path d="M0 7C-2 5 -9 1 -9 -4C-9 -9 -3 -11 0 -7C3 -11 9 -9 9 -4C9 1 2 5 0 7Z" fill="white"/>')
svg_icon('cloud_back','<circle cx="-3" cy="-5" r="6.8" fill="white"/>')
svg_icon('cloud_front','<path d="M-7 8A5 5 0 0 1 -7 -2A8 8 0 0 1 8 -1A4.6 4.6 0 0 1 8 8Z" fill="white"/>')
svg_icon('cloud_outline','<path d="M-7 8A5 5 0 0 1 -7 -2A8 8 0 0 1 8 -1A4.6 4.6 0 0 1 8 8Z" fill="none" stroke="white" stroke-width="1.5"/>')
def instrument_icon(p,id,x,y,w,h,aod=False):
 ink,ice,lilac,mid,dim=native_colors
 # In the old AOD branch the full original icon was tinted mid; for
 # opaque colored pieces use the same mid tint. Front outlines stay
 # mid to match full-image tint rather than leaving black internal lines.
 parts={
  'battery': [('battery_body',ice),('battery_bolt','#050610')],
  'heart':[('heart_mask',lilac)],
  'cloud':[('cloud_back',lilac),('cloud_front',ice),('cloud_outline','#000000')],
  'directions_walk':[('directions_walk','#FFFFFF')]
 }[id]
 q=group(p,'Icon_'+id,x,y,w,h)
 for res,color in parts:image(q,res,0,0,w,h,mid if aod else color)
 return q
DAY='([DAY_OF_WEEK]==1 ? "SUN" : [DAY_OF_WEEK]==2 ? "MON" : [DAY_OF_WEEK]==3 ? "TUE" : [DAY_OF_WEEK]==4 ? "WED" : [DAY_OF_WEEK]==5 ? "THU" : [DAY_OF_WEEK]==6 ? "FRI" : "SAT")'
weather=('%s%s','([WEATHER.IS_AVAILABLE] && ![WEATHER.IS_ERROR] ? numberFormat("0",[WEATHER.TEMPERATURE]) : "--")','([WEATHER.IS_AVAILABLE] && ![WEATHER.IS_ERROR] ? "°" : "")')
HR='clamp([HEART_RATE],0,240)'
pulse=f'({HR}>0 ? numberFormat("0",round({HR})) : "--")'
# Dynamic gauge, centre-local geometry (all original sizes).
def gauge(p,theme,value,ratio,icon,ink,accent,dim,ticked,available='1'):
 if ticked:
  pd=draw(p,76,76)
  for i in range(31):
   aa=222+i*9.2;pp=posnum(aa,29 if i%5==0 else 31,38);qq=posnum(aa,35,38)
   a=N(pd,'Line',startX=pp[0],startY=pp[1],endX=qq[0],endY=qq[1])
   stroke=N(a,'Stroke',color=dim,thickness=3,cap='ROUND')
   tr(stroke,'color',f'({available}) && ({ratio}) >= {i/30:.8f} ? {color_value(accent)} : {color_value(dim)}')
 else:
  arc(p,38,38,33,222,498,dim,5,w=76,h=76);arc(p,38,38,33,222,f'222+276*({ratio})',accent,5,available,w=76,h=76)
 a='222+276*('+ratio+')';x,y=pos(a,33,38)
 for rr,col in [(6.8,'#000000'),(4.8,accent)]:
  e=circ(p,38,38,rr,col,w=76,h=76,alpha=('1' if available=='1' else f'(({available}) ? 1 : 0)'));tr(e,'x',x+'-'+str(rr));tr(e,'y',y+'-'+str(rr))
 text(p,4,18,68,36,20,ink,value,'index')
 instrument_icon(p,icon,22,50,32,32)
# move groups to the source sector centre, preserving original 76x76 envelope.
def instrument_group(g,i,aod,name):
 a=R(('liveangle' if aod else 'movingangle')+str(i));z=R(('livesize' if aod else 'movingsize')+str(i))
 x,y=pos(a,68);p=group(g,name,202,202,76,76)
 tr(p,'x',x+'-38');tr(p,'y',y+'-38');tr(p,'scaleX',z);tr(p,'scaleY',z)
 if not aod:tr(p,'alpha',f'{z} < .40 ? 0 : 255')
 return p,a,z
def instrument(p,a,z,i,aod,theme,cs):
 ink,ice,lilac,mid,dim=cs;c=mix(mid,ink,.22)
 for mode in ['weather','battery','date','pulse','steps']:
  b=cond(p,mode,f'[CONFIGURATION.instrument{i+1}] == "{mode}"')
  if mode=='weather':
   instrument_icon(b,'cloud',18,5,40,40,aod);text(b,4,38,68,30,17 if aod else 20,c if aod else ink,weather,'index')
  elif mode=='date':
   text(b,0,6,76,26,13 if aod else 14,mid if aod else ink,DAY,'small')
   if not aod:
    q=N(draw(b,76,76),'RoundRectangle',x=15,y=37,width=46,height=30,cornerRadiusX=15,cornerRadiusY=15);N(q,'Fill',color=lilac)
   text(b,8,34,60,35,17,c if aod else '#000000','[DAY]','index')
  elif aod:
   instrument_icon(b,('battery' if mode=='battery' else 'heart') if mode!='steps' else 'directions_walk',22,9,32,32,True)
   val='[BATTERY_PERCENT]' if mode=='battery' else pulse if mode=='pulse' else '[STEP_COUNT]'
   text(b,0,36,76,34,16,c,val,'index')
  else:
   if mode=='battery':gauge(b,theme,'[BATTERY_PERCENT]','clamp([BATTERY_PERCENT]/100,0,1)','battery',ink,ice,dim,False)
   elif mode=='pulse':gauge(b,theme,pulse,f'clamp(({HR})/120,0,1)','heart',ink,lilac,dim,True,f'{HR}>0')
   else:gauge(b,theme,'[STEP_COUNT]','clamp([STEP_COUNT]/clamp([STEP_GOAL],1,2147483647),0,1)','directions_walk',ink,ice,dim,False)
# Wide weather/date branches preserve original code conditions; separate from compact group to avoid clipping.
def wide_instruments(g,i,a,z,aod,theme,cs):
 ink,ice,lilac,mid,dim=cs
 if aod:return
 # Stale readings use the compact unavailable badge, with no stale numeric value.
 weatherwide=f'{wide_plan[i][0]} && [WEATHER.IS_AVAILABLE] && ![WEATHER.IS_ERROR] && [WEATHER.DAY_TEMPERATURE_HIGH]>[WEATHER.DAY_TEMPERATURE_LOW]'
 datewide=wide_plan[i][1]
 # Only allow broad variant at stable resting geometry; during a jump use compact badges.
 stable=f'{R("mq")}>=1'
 wb=cond(g,f'weatherwide{i}',f'[CONFIGURATION.instrument{i+1}]=="weather" && ({weatherwide}) && {stable}')
 # original arc centered on axle, oriented toward slot angle.
 p=group(wb,'WeatherRange');tr(p,'angle',a)
 arc(p,240,240,92,-30,30,dim,4)
 progress='clamp(([WEATHER.TEMPERATURE]-[WEATHER.DAY_TEMPERATURE_LOW])/clamp([WEATHER.DAY_TEMPERATURE_HIGH]-[WEATHER.DAY_TEMPERATURE_LOW],1,1000),0,1)'
 arc(p,240,240,92,-30,f'-30+60*{progress}',lilac,4)
 xx,yy=pos(f'-30+60*{progress}',92)
 for rr,col in [(6.8,'#000000'),(4.6,ice)]:
  e=circ(p,240,240,rr,col);tr(e,'x',xx+'-'+str(rr));tr(e,'y',yy+'-'+str(rr))
 for delta,expr in [(-40,'[WEATHER.DAY_TEMPERATURE_LOW]'),(39,'[WEATHER.DAY_TEMPERATURE_HIGH]')]:
  x,y=pos(f'{a}+{delta}',93);text(wb,0,0,38,24,12,lilac,expr,dx=x+'-19',dy=y+'-12')
 x,y=pos(a,62);q=instrument_icon(wb,'cloud',0,0,37,37);tr(q,'x',x+'-38');tr(q,'y',y+'-18.5')
 text(wb,0,0,52,38,21,ink,weather,'index',dx=x+'-10',dy=y+'-19')
 db=cond(g,f'datewide{i}',f'[CONFIGURATION.instrument{i+1}]=="date" && ({datewide}) && {stable}')
 x,y=pos(a,72);p=group(db,'WideDate',189,222,102,36);tr(p,'x',x+'-51');tr(p,'y',y+'-18')
 q=N(draw(p,102,36),'RoundRectangle',x=0,y=0,width=102,height=36,cornerRadiusX=18,cornerRadiusY=18);N(q,'Fill',color=dim)
 text(p,2,0,58,36,14,ink,DAY)
 q=N(draw(p,102,36),'RoundRectangle',x=57,y=3,width=42,height=30,cornerRadiusX=15,cornerRadiusY=15);N(q,'Fill',color=lilac)
 text(p,57,0,42,36,15.8,'#000000','[DAY]','index')
 return weatherwide,datewide,stable
# Render one exact scene for all three native palette presets; no palette trees.
for theme,cs in [('native',native_colors)]:
 ink,ice,lilac,mid,dim=cs
 branch=scene
 for aod in [False,True]:
  g=group(branch,theme+('_ambient' if aod else '_active'));N(g,'Localization',locales='en_US',calendar='GREGORIAN')
  g.set('alpha','0' if aod else '255');N(g,'Variant',mode='AMBIENT',target='alpha',value='255' if aod else '0')
  ha=R('ha' if aod else 'hmove');ma=R('ma' if aod else 'mmove')
  if not aod:
   secg=cond(g,'seconds_enabled','[CONFIGURATION.seconds]=="sec_on"')
   dots=N(secg,'PartDraw',x=0,y=0,width=480,height=480,tintColor=mid)
   for i in range(60):
    a=f'{i*6}-{R("drum")}*6';dist=gap(a,0);v=smooth(7,11,dist);x,y=pos(a,218)
    if i%2:
     e=N(dots,'Ellipse',x=238,y=238,width=4,height=4);f=N(e,'Fill',color='#FFFFFF');tr(f,'color',f'colorArgb(round(255*clamp({v},0,1)),255,255,255)');tr(e,'x',x+'-2');tr(e,'y',y+'-2')
    else:
     orient=f'{dist}<=87 ? (({a}+900)%360-180) : (({a}+720)%360-180)'
     faint=f'(.2+.8*{smooth(0,3,f"abs({dist}-87)")})'
     text(secg,0,0,35,25,11.1,mix(ink,mid,.48),f'{i:02}','code','literal',alpha=f'{v}*{faint}',angle=orient,dx=x+'-17.5',dy=y+'-12.5')
   stack=f'(1-{smooth(1,11,gap(ma,0))})'
   b=rect(secg,219,10,42,26,13,lilac);tr(b,'y',f'10-1.2*{stack}');tr(b,'height',f'26-6*{stack}')
   text(secg,219,7,42,32,15,'#09071B','[SECOND_Z]','index',dy=f'7-4.2*{stack}')
  # Exact chapter radii and fades, but draw each nonoverlapping tick set
  # in one small number of native PartDraw buffers, not one full-dial buffer
  # for every line. White per-stroke alpha masks receive the palette tint.
  tick_batches={}
  def tick(x1,y1,x2,y2,col,width,alpha=None):
   pd=tick_batches.get(col)
   if pd is None:
    pd=N(g,'PartDraw',x=0,y=0,width=480,height=480,tintColor=col);tick_batches[col]=pd
   a=N(pd,'Line',startX=x1,startY=y1,endX=x2,endY=y2)
   st=N(a,'Stroke',color='#FFFFFF',thickness=width,cap='ROUND')
   if alpha is not None:tr(st,'color',f'colorArgb(round(255*clamp({alpha},0,1)),255,255,255)')
  for i in range(60):
   a=i*6;big=i%5==0;vis=smooth(12.4,15,gap(a,ma)) if big else smooth(9.1,11.4,gap(a,ma))
   if big:
    x,y=posnum(a,183);text(g,x-26,y-17,52,34,15.5,mix(ink,dim,.5 if aod else 0),f'{i:02}','code','literal',alpha=vis)
    x,y=posnum(a,126);v=f'{smooth(16,21,gap(a,ha))}*{smooth(9,12,gap(a,ma))}'
    text(g,x-24,y-18,48,36,16,mix(lilac,dim,.4 if aod else 0),str(i//5 or 12),'index','literal',alpha=v)
    if aod:tick(*posnum(a,210),*posnum(a,218),mid,2.5)
   else:
    tick(*posnum(a,181 if aod else 179),*posnum(a,187 if aod else 188),mix(mid,dim,.42 if aod else 0),2.7 if aod else 4.2,vis)
  for i in range(120):
   if aod and i%2:continue
   a=i*3;v=f'{smooth(8,11,gap(a,ha))}*{smooth(8,11,gap(a,ma))}'
   c=ice if i%10==0 else mid if i%2==0 else dim
   tick(*posnum(a,146 if i%10==0 else 150 if i%2==0 else 152),*posnum(a,158),mix(c,dim,.65 if aod else 0),(3.7 if i%10==0 else 2.45)-(.8 if aod else 0),v)
  for i in range(4):
   a=R(('liveangle' if aod else 'movingangle')+str(i));z=R(('livesize' if aod else 'movingsize')+str(i))
   wide=wide_instruments(g,i,a,z,aod,theme,cs)
   parent=g
   if wide:
    ww,dw,st=wide
    parent=cond(g,'compact'+str(i),f'!(([CONFIGURATION.instrument{i+1}]=="weather" && ({ww}) && {st}) || ([CONFIGURATION.instrument{i+1}]=="date" && ({dw}) && {st}))')
   p,a,z=instrument_group(parent,i,aod,f'Instrument{i+1}')
   instrument(p,a,z,i,aod,theme,cs)
  # Original axle-connected hands and lenses, separate radii allow alignment.
  hc=mix(lilac,mid,.06 if aod else 0);mc=mix(ice,mid,.04 if aod else 0)
  for a,r,wd,c in [(ha,126,17,hc),(ma,183,4.5 if aod else 7.5,mc)]:
   x,y=pos(a,1);xx,yy=pos(a,r-20);line(g,x,y,xx,yy,'#000000',wd+5);line(g,x,y,xx,yy,c,wd)
   if wd>10:x,y=pos(a,3);line(g,x,y,xx,yy,'#000000',wd-8+(3 if aod else 0))
  for a,r,fill,c,number,previous,changed in [(ha,126,True,hc,'[HOUR_1_12]','([HOUR_1_12]+10)%12+1','([SECOND]==0 && [MINUTE]==0)'),(ma,183,False,mc,'[MINUTE_Z]','numberFormat("00",([MINUTE]+59)%60)','[SECOND]==0')]:
   x,y=pos(a,r);p=group(g,'HourLens' if fill else 'MinuteLens',212,212,56,56);tr(p,'x',x+'-28');tr(p,'y',y+'-28')
   circ(p,28,28,28,'#000000',w=56,h=56);circ(p,28,28,24,c if fill and not aod else '#000000',w=56,h=56);circ(p,28,28,24,c,2.6 if aod else 4,w=56,h=56)
   fg='#0A0D17' if fill and not aod else c
   if not aod:
    aa=f'({changed} ? 1-{R("q")} : 0)';bb=f'({changed} ? {R("q")} : 1)'
    text(p,2,0,52,56,23,fg,previous,'lens',alpha=aa,dy=f'-{R("q")}*4')
    text(p,2,0,52,56,23,fg,number,'lens',alpha=bb,dy=f'({changed} ? 4*(1-{R("q")}) : 0)')
   else:text(p,2,0,52,56,23,fg,number,'lens')
  circ(g,240,240,14,'#000000');circ(g,240,240,10,mc);circ(g,240,240,6.7 if aod else 5.3,'#0A0C16')
# Native selectable provider slot outside lens sweep. WFF4 tap bounds fixed; no
# false claim that the four moving instruments are native provider tap zones.
slot=N(scene,'ComplicationSlot',slotId='1',displayName='provider',x=183,y=452,width=114,height=24,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY');N(slot,'BoundingRoundBox',x=0,y=0,width=114,height=24,cornerRadius=12)
N(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
for typ in ['SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY']:
 c=N(slot,'Complication',type=typ)
 if typ=='EMPTY':continue
 rr=N(draw(c,114,24),'RoundRectangle',x=2,y=0,width=110,height=24,cornerRadiusX=12,cornerRadiusY=12);N(rr,'Fill',color='#DF172036')
 if typ=='MONOCHROMATIC_IMAGE':image(c,'[COMPLICATION.MONOCHROMATIC_IMAGE]',48,2,20,20,'#F0F4FF');continue
 image(c,'[COMPLICATION.MONOCHROMATIC_IMAGE]',9,3,18,18,'#F0F4FF')
 expr='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else 'textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'
 text(c,30,0,77,24,12,'#F0F4FF',expr,'system')
normalize_tree(W);ET.indent(W);(P/'res/raw/watchface.xml').write_text(ET.tostring(W,encoding='unicode'))
from xml.sax.saxutils import escape
(P/'res/values/strings.xml').write_text('<resources><string name="app_name">Loupe</string>'+''.join(f'<string name="{k}">{escape(v)}</string>' for k,v in names.items())+'</resources>')
