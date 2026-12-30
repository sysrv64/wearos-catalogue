"""Turnpoint WFF4: source-faithful geometry, analytic live layout, actual system readings.
The original CJS with its own simulated preview is kept under source/concept.
"""
from pathlib import Path
import math,json,sys,subprocess,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from batch_static_draws import batch_static_draws
import xml.etree.ElementTree as ET
P=Path(sys.argv[1]).resolve()
# Canonical live XML is hand-maintained and contains the native companion scene.
if (P/'res/raw/watchface.xml').is_file():
    raise SystemExit('Canonical runtime XML exists; regenerate assets with generate-assets.py, not the historical scene generator.')
D=P/'res/drawable-nodpi'
D.mkdir(exist_ok=True)
def N(p,t,**a):return ET.SubElement(p,t,{k:str(v) for k,v in a.items()})
def tr(p,k,v):N(p,'Transform',target=k,value=v)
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
def arc(p,x,y,r,start,end,col,width,alpha=None):
 pd=draw(p);a=N(pd,'Arc',centerX=x,centerY=y,width=2*r,height=2*r,startAngle=start,endAngle=end if not isinstance(end,str) else start);N(a,'Stroke',color=col,thickness=width,cap='ROUND')
 if isinstance(end,str):tr(a,'endAngle',end)
 if alpha:tr(pd,'alpha',f'round(255*clamp({alpha},0,1))')
 return a
def text(p,x,y,w,h,size,col,expression,face='small',style='value',alpha=None,angle=None,dx=None,dy=None):
 # concept label h is cap height; original font outlines use cap 1432/2048.
 q=N(p,'PartText',x=round(x),y=round(y),width=round(w),height=round(h))
 t=N(q,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
 f=N(t,'Font',family='SYNC_TO_DEVICE' if face=='system' else 'turnpoint_'+face,size=round(size*2048/1432,2),color=col)
 # WFF + is numeric addition, not string concatenation. Use typed Template parameters.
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
 q=line(p,0,239,240,241,'#000000',1);tr(q,'startX',e);N(q,'Reference',name=n,source='startX',defaultValue=0)
def mix(a,b,t):
 return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02X}' for i in [1,3,5])
palettes={'glacier':['#F0F4FF','#B6E7FF','#B6B3FF','#8394CC','#333954'],'ivory':['#FFF6E4','#FFE4AC','#BADEFF','#A69FB9','#383344'],'mono':['#FFFFFF','#F1F5FF','#D3D7E5','#9BA3B4','#343944']}
W=ET.Element('WatchFace',width='480',height='480');N(W,'Metadata',key='CLOCK_TYPE',value='ANALOG');N(W,'Metadata',key='PREVIEW_TIME',value='09:33:44')
C=N(W,'UserConfigurations')
names={'palette':'Palette','glacier':'Glacier','ivory':'Ivory','mono':'Mono','seconds':'Seconds drum','sec_on':'Show seconds','sec_off':'Hide seconds','weather':'Weather','battery':'Battery','date':'Date','pulse':'Heart rate','steps':'Steps','none':'None','provider':'Optional provider'}
names={'palette':'Palette','glacier':'Glacier','ivory':'Ivory','mono':'Mono','provider':'Optional provider','midpoint':'At halfway deadline'}
def config(id,default,opts,label):
 names[id]=label;c=N(C,'ListConfiguration',id=id,displayName=id,defaultValue=default)
 for key,desc in opts:
  names[key]=desc;N(c,'ListOption',id=key,displayName=key)
def numeric_opts(prefix,start,stop,formatter):
 return [(prefix+str(i),formatter(i)) for i in range(start,stop+1)]
config('palette','glacier',[(k,k.title()) for k in palettes],'Palette')
config('start_hour','hour9',numeric_opts('hour',0,23,lambda i:f'{i:02d}'),'Start: hour (24h)')
# Two short native lists exactly reproduce every minute (WFF4 has no time picker).
config('start_minute_tens','startt20',[(f'startt{i}',f'{i:02d}') for i in range(0,60,10)],'Start: minutes (10s)')
config('start_minute_ones','startu9',numeric_opts('startu',0,9,lambda i:f'+{i}'),'Start: + minutes')
# A base 0/10/.../50 plus 1..10 covers exactly 1..60 (no invalid zero duration).
config('duration_base','durbase40',[(f'durbase{i}',f'{i} min') for i in range(0,60,10)],'Trip duration: base')
config('duration_add','duradd6',numeric_opts('duradd',1,10,lambda i:f'+{i} min'),'Trip duration: + minutes')
# Two small additive lists cover 0..30; 0+0 is automatic halfway, otherwise
# the requested turn is clamped to halfway exactly like the original model.
config('turn_base','turnbase0',[(f'turnbase{i}',('0 (auto if +0)' if i==0 else f'{i} min')) for i in range(0,30,10)],'Turn early: base')
config('turn_add','turnadd0',numeric_opts('turnadd',0,10,lambda i:'0 (auto if base 0)' if i==0 else f'+{i} min'),'Turn early: + minutes')
readings=[('pulse','Heart rate'),('battery','Battery'),('steps','Steps and goal'),('weather','Current temperature'),('none','Off')]
config('instrument_left','pulse',readings,'Left instrument')
config('instrument_right','battery',readings,'Right instrument')
def select_values(id,prefix,values,default):
 return '('+' : '.join(f'[CONFIGURATION.{id}] == "{prefix}{i}" ? {i}' for i in values if i!=default)+' : '+str(default)+')'
def select_num(id,prefix,start,stop,default):
 return select_values(id,prefix,range(start,stop+1),default)
scene=N(W,'Scene',backgroundColor='#000000')
calc=group(scene,'PlanMath');N(calc,'Localization',locales='en_US',calendar='GREGORIAN')
start_minute=select_values('start_minute_tens','startt',range(0,60,10),20)+'+'+select_num('start_minute_ones','startu',0,9,9)
ref(calc,'start',select_num('start_hour','hour',0,23,9)+'*3600+('+start_minute+')*60')
duration=select_values('duration_base','durbase',range(0,60,10),40)+'+'+select_num('duration_add','duradd',1,10,6)
ref(calc,'duration','('+duration+')*60')
turn=select_values('turn_base','turnbase',range(0,30,10),0)+'+'+select_num('turn_add','turnadd',0,10,0)
# Compare the selected sum to zero; preserve both automatic and exact early turns.
ref(calc,'turn',f'(({turn}) == 0 ? {R("duration")}/2 : clamp(({turn})*60,0,{R("duration")}/2))')
def refs(aod):
 pfx='a' if aod else 'l'
 q=lambda n:R(pfx+n)
 def put(n,v):ref(calc,pfx+n,v)
 put('clock','[HOUR_0_23]*3600+[MINUTE]*60'+('' if aod else '+[SECOND]+[MILLISECOND]/1000'))
 put('elapsed',f'({q("clock")}-{R("start")}+86400)%86400')
 put('inplan',f'{q("elapsed")} <= {R("duration")}+300 ? 1 : 0')
 put('walkelapsed',f'{q("inplan")} == 1 ? {q("elapsed")} : 0')
 put('eta',f'{R("start")}+2*clamp({q("walkelapsed")},0,{R("turn")})')
 put('remaining',f'{q("inplan")} == 1 ? clamp({q("eta")}-{R("start")}-{q("walkelapsed")},0,3600) : 0')
 put('end',q('remaining')+'/20')
 put('offset',f'-(({q("clock")}+{q("remaining")}/2)%3600)/10')
 put('goal',f'({R("duration")}-{q("walkelapsed")}-{q("remaining")}/2)/10')
 put('back',f'{q("walkelapsed")} >= {R("turn")} && {q("inplan")} == 1 ? 1 : 0')
 put('arrived',f'{q("walkelapsed")} >= 2*{R("turn")} && {q("inplan")} == 1 ? 1 : 0')
 put('signal',f'{q("back")} == 1 && {q("arrived")} == 0 && {q("walkelapsed")} < {R("turn")}+60 ? 1 : 0')
 put('countdown',f'ceil(clamp({q("back")} == 1 ? {q("remaining")} : {R("turn")}-{q("walkelapsed")},0,3600))')
 put('compact',f'1-({smooth(51.8,53.8,q("end"))})')
 put('gaugeScale',f'.925-.103*({smooth(70,89,q("end"))})')
 put('gaugeY',f'274+9*({smooth(70,89,q("end"))})+8*({smooth(38,51,q("end"))})*(1-({smooth(54,61,q("end"))}))')
 return q
qs={aod:refs(aod) for aod in (False,True)}
def rgb(c):return 'colorRgb('+','.join(str(int(c[k:k+2],16)) for k in [1,3,5])+')'
def clock_expr(t):return (f'floor(({t})/3600)%24',f'floor(({t})/60)%60')
def native_clock(p,x,y,w,h,size,col):
 fontsize=round(size*2048/1432,2)
 # TimeText has no auto-size and WFF4 lacks verticalAlign. Give the original
 # font its full ascender+descender line box while preserving the visual center.
 h=max(h,math.ceil(fontsize*2400/2048)+2)
 q=N(p,'DigitalClock',x=round(x-w/2),y=round(y-h/2),width=w,height=h)
 t=N(q,'TimeText',x=0,y=0,width=w,height=h,format='hh:mm',hourFormat='24',align='CENTER')
 N(t,'Font',family='turnpoint_lens',size=fontsize,color=col)
 return q
# Explicit digit resource selection: no locale, printf, multi-parameter text,
# numberFormat or font fallback between the plan math and visible pixels.
def number_pair(p,name,x,y,w,h,size,col,face,first,second):
 g=group(p,name,round(x-w/2),round(y-h/2),w,h)
 scale=min(size/134,(w-2)/(5*113 if face=='code' else 4*119+50),(h-2)/146)
 cell=(113 if face=='code' else 119)*scale
 colon=(113 if face=='code' else 50)*scale
 left=(w-4*cell-colon)/2
 def slot(i,ex,left):
  c=N(g,'Condition');a=N(c,'Expressions')
  for d in range(10):N(a,'Expression',name=f'd{d}').text=f'({ex}) == {d}'
  for d in range(10):
   b=N(c,'Compare',expression=f'd{d}')
   image(b,f'tp_num_{face}_{d}',round(left),round((h-146*scale)/2),round(cell),round(146*scale),col)
 slot(0,f'floor(({first})/10)',left)
 slot(1,f'({first})%10',left+cell)
 image(g,f'tp_num_{face}_colon',round(left+2*cell),round((h-146*scale)/2),round(colon),round(146*scale),col)
 slot(3,f'floor(({second})/10)',left+2*cell+colon)
 slot(4,f'({second})%10',left+3*cell+colon)
 return g
def plan_clock(p,name,x,y,w,h,size,col,t):
 return number_pair(p,name,x,y,w,h,size,col,'index',*clock_expr(t))
def ambient_minutes(p,x,y,w,h,size,col,expr):
 g=group(p,'CountdownMinutes',round(x-w/2),round(y-h/2),w,h)
 for double in (False,True):
  scale=min(size/134,(w-2)/((6 if double else 5)*113),(h-2)/146);cell=113*scale;cy=round((h-146*scale)/2)
  b=cond(g,'two_digits' if double else 'one_digit',f'({expr}) {">=" if double else "<"} 10')
  q=group(b,'MinutesTwo' if double else 'MinutesOne',0,0,w,h)
  digits=[f'floor(({expr})/10)',f'({expr})%10'] if double else [expr]
  left=(w-(len(digits)+4)*cell)/2
  for i,e in enumerate(digits):
   c=N(q,'Condition');a=N(c,'Expressions')
   for d in range(10):N(a,'Expression',name=f'd{d}').text=f'({e}) == {d}'
   for d in range(10):image(N(c,'Compare',expression=f'd{d}'),f'tp_num_code_{d}',round(left+i*cell),cy,round(cell),round(146*scale),col)
  image(q,'tp_num_code_min',round(left+len(digits)*cell),cy,round(4*cell),round(146*scale),col)
 return g
def text2(p,x,y,w,h,size,col,e,face='small',a=None):
 # The original cap-height scaling and glyph contours are retained.
 return text(p,x-w/2,y-h/2,w,h,size,col,e,face,alpha=a)
def graphic(g,radius,a,col,w):
 x,y=pos(a,radius)
 circ(g,240,240,1,'#000000') # zero-impact center, actual symbol below
 c=circ(g,240,240,w/2,col);tr(c,'x',x+'-'+str(w/2));tr(c,'y',y+'-'+str(w/2))
def move_group(g,name,x,y,w,h,a=None,scale=None,alpha=None):
 q=group(g,name,0,0,w,h)
 tr(q,'x',str(x));tr(q,'y',str(y))
 if a:tr(q,'angle',a)
 if scale:tr(q,'scaleX',scale);tr(q,'scaleY',scale)
 if alpha:tr(q,'alpha',f'round(255*clamp({alpha},0,1))')
 return q
def symbol(g,resource,x,y,w=24,h=24,tint=None):
 return image(g,resource,round(x-w/2),round(y-h/2),round(w),round(h),tint)
def icon_at(g,name,x,y,c,w=24):
 return symbol(g,name,x,y,w*4/3,w*4/3,c)
def data_slot():
 slot=N(scene,'ComplicationSlot',slotId='1',displayName='provider',x=197,y=353,width=86,height=25,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
 N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY');N(slot,'BoundingRoundBox',x=0,y=0,width=86,height=25,cornerRadius=12);N(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
 for typ in ['SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY']:
  c=N(slot,'Complication',type=typ)
  if typ=='EMPTY':continue
  q=N(draw(c,86,25),'RoundRectangle',x=0,y=0,width=86,height=25,cornerRadiusX=12.5,cornerRadiusY=12.5);N(q,'Fill',color='#DF172036')
  if typ=='MONOCHROMATIC_IMAGE':image(c,'[COMPLICATION.MONOCHROMATIC_IMAGE]',33,3,19,19,'#F0F4FF');continue
  ib=cond(c,'provider_icon','textLength([COMPLICATION.MONOCHROMATIC_IMAGE])>0');image(ib,'[COMPLICATION.MONOCHROMATIC_IMAGE]',6,3,19,19,'#F0F4FF')
  fb=cond(c,'fallback_icon','textLength([COMPLICATION.MONOCHROMATIC_IMAGE])==0');image(fb,'monitoring',6,3,19,19,'#F0F4FF')
  e='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else 'textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'
  text(c,28,0,55,25,12,'#F0F4FF',e,'system')
def icon_state(g,q,x,y,col,w,aod=False):
 for name,ex in [('check',f'{q("arrived")} == 1'),('nav',f'{q("back")} == 1 && {q("signal")} == 0 && {q("arrived")} == 0'),('uturn',f'{q("arrived")} == 0 && ({q("back")} == 0 || {q("signal")} == 1)')]:
  b=cond(g,name,ex);icon_at(b,name,x,y,col,w)
def countdown_text(g,q,x,y,w,h,size,col,aod):
 # One visible label per state, with the same cap height and position.
 home=cond(g,'countdown_home',q('arrived')+' == 1')
 text2(home,x,y,w,h,size,col,'"HOME"','code')
 turn=cond(g,'countdown_turn',q('arrived')+' == 0 && '+q('signal')+' == 1')
 text2(turn,x,y,w,h,size,col,'"TURN"','code')
 timer=cond(g,'countdown_number',q('arrived')+' == 0 && '+q('signal')+' == 0')
 if aod:ambient_minutes(timer,x,y,w,h,size,col,f'ceil({q("countdown")}/60)')
 else:number_pair(timer,'CountdownDigits',x,y,w,h,size,col,'code',f'floor({q("countdown")}/60)',f'{q("countdown")}%60')
for theme,cs in palettes.items():
 paper,cold,purple,mid,dim=cs
 branch=cond(scene,'palette_'+theme,f'[CONFIGURATION.palette] == "{theme}"')
 for aod in (False,True):
  q=qs[aod];hot=not aod
  g=group(branch,('Ambient_' if aod else 'Active_')+theme)
  if aod:g.set('alpha','0')
  N(g,'Localization',locales='en_US',calendar='GREGORIAN')
  N(g,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0)
  ink=mix(paper,mid,.5 if aod else 0);ice=mix(cold,mid,.45 if aod else 0);lilac=mix(purple,mid,.35 if aod else 0)
  # Original wall clock minute chapter: ticks rotate, labels remain upright.
  ticks=group(g,'Wall_ticks');tr(ticks,'angle',q('offset'))
  for i in range(60):
   if i%5!=0:line(ticks,*posnum(i*6,185 if aod else 183),*posnum(i*6,191 if aod else 192),mix(mid,dim,.4 if aod else 0),2.4 if aod else 4.2)
   else:
    x,y=pos(f'{i*6}+{q("offset")}',187)
    num=move_group(g,'Minute_'+str(i),x+'-23',y+'-15',46,30)
    image(num,'minute_'+str(i),0,0,46,30,ink)
  for i in range(120):
   if aod and i%2:continue
   a=i*3
   line(ticks,*posnum(a,155 if i%10==0 else 163 if i%2 else 160),*posnum(a,168),ice if i%10==0 else dim if i%2 else mid,(2.8 if aod else 3.8) if i%10==0 else (1.8 if aod else 2.5))
  # Ring counting backwards from the actual daily plan deadline.
  if hot:
   plan=cond(g,'scheduled',q('inplan')+' == 1')
   for i in range(2,59):
    theta=f'({q("goal")}-{i*6})';x,y=pos(theta,218)
    if i%2:
     e=circ(plan,240,240,2.1,mid);tr(e,'x',x+'-2.1');tr(e,'y',y+'-2.1')
    else:
     ang=f'(({theta}+180+720)%360-180)'
     rot=f'(abs({ang}) < 90 ? {ang} : (({theta}+720)%360-180))'
     n=move_group(plan,'Deadline_'+str(i),x+'-16',y+'-11',32,22,a=rot,alpha=f'.4+.6*({smooth(90,86,"abs("+rot+")")})')
     image(n,'deadline_'+str(i),0,0,32,22,mix(ink,mid,.4))
  circ(g,240,240,145,dim,1.8 if aod else 2.8)
  # Arc uses increasing normalized angle and guarded nonzero sweep, as source.
  r=cond(g,'positive_return',q('inplan')+' == 1 && '+q('remaining')+' > 0')
  ar=arc(r,240,240,145,0,q('end'),ice,3 if aod else 5);tr(ar,'startAngle','-'+q('end'))
  spare=cond(g,'spare_time',q('inplan')+' == 1 && '+q('goal')+'-'+q('end')+' > .08')
  ar=arc(spare,240,240,145,0,f'clamp({q("goal")},0,{q("end")}+359.999)',lilac,3 if aod else 5);tr(ar,'startAngle',q('end'))
  # Flag drawn after ring exactly at 217 radius.
  flag_plan=cond(g,'scheduled_flag',q('inplan')+' == 1')
  x,y=pos(q('goal'),217)
  f=move_group(flag_plan,'Deadline_flag',x+'-16',y+'-16',32,32)
  if hot:circ(f,16,16,14,lilac,w=32,h=32)
  icon_at(f,'flag',16,16,lilac if aod else '#121327',18.72)
  # Solid present pointer and hollow ETA pointer; no false ETA hand in idle.
  def needle(parent,a,c,width,opened):
   x,y=pos(a,129)
   line(parent,240,240,x,y,c,width)
   if opened:line(parent,240,240,x,y,'#000000',width-7+(2 if aod else 0))
   x,y=pos(a,145)
   for rad,c2 in [(10,'#000000'),(6 if aod else 7,c)]:
    e=circ(parent,240,240,rad,c2);tr(e,'x',x+'-'+str(rad));tr(e,'y',y+'-'+str(rad))
  eta_plan=cond(g,'scheduled_needle',q('inplan')+' == 1')
  needle(eta_plan,q('end'),lilac,17,True);needle(g,'-'+q('end'),ice,5 if aod else 8,False)
  circ(g,240,240,14,'#000000');circ(g,240,240,9,ice,3 if aod else 4)
  # Outbound/return state changes keep labels out of converging hands.
  readouts=cond(g,'scheduled_readouts',q('inplan')+' == 1')
  top=group(readouts,'Top_readouts');tr(top,'alpha',f'round(255*(1-{q("compact")}))')
  bg=N(draw(top),'RoundRectangle',x=174,y=126,width=132,height=36,cornerRadiusX=18,cornerRadiusY=18)
  N(bg,'Fill',color=lilac)
  if aod:
   r=N(draw(top),'RoundRectangle',x=176,y=128,width=128,height=32,cornerRadiusX=16,cornerRadiusY=16);N(r,'Fill',color='#000000')
  elif hot:
   pulse='(.79+.21*cos(rad([SECOND]*360+[MILLISECOND]*0.36)))'
   cols=[f'round({int(lilac[k:k+2],16)}+({int(ice[k:k+2],16)-int(lilac[k:k+2],16)})*{pulse})' for k in [1,3,5]]
   tr(bg.find('Fill'),'color',f'{q("signal")} == 1 ? colorRgb('+','.join(cols)+f') : {rgb(lilac)}')
  dark=lilac if aod else '#111328'
  icon_state(top,q,197,144,dark,24,aod);countdown_text(top,q,255,144,77,32,17 if aod else 20,dark,aod)
  icon_at(top,'home',202,185,lilac,24);plan_clock(top,'RouteEtaDigits',253,185,75,32,18.5,ink,q('eta'))
  for side in [-1,1]:
   x=f'240+({side})*(73+{q("end")}*.17)';y=f'174+{q("end")}*.9'
   box=move_group(readouts,'Side_countdown' if side==-1 else 'Side_ETA',x+'-38',y+'-31',76,62,alpha=q('compact'))
   if side==-1:icon_state(box,q,38,14,lilac,21.36,aod);countdown_text(box,q,38,40,63,30,15.5 if aod else 16.5,lilac,aod)
   else:icon_at(box,'home',38,14,lilac,24);plan_clock(box,'RouteEtaDigits',38,40,60,30,17.6,ink,q('eta'))
  idle=cond(g,'idle',q('inplan')+' == 0')
  icon_at(idle,'flag',194,144,lilac,22);text2(idle,254,144,105,32,19,lilac,'"READY"','code')
  icon_at(idle,'home',202,185,lilac,24);plan_clock(idle,'PlanDeadlineDigits',253,185,75,32,18.5,ink,f'{R("start")}+{R("duration")}')
  # Real measured heart rate and charge, with source tick arcs & motions.
  for side,x,accent in [('left',154,lilac),('right',326,ice)]:
   for name,data,ratio,icon,ticked,valid in [
    ('pulse','(clamp([HEART_RATE],0,240)>0 ? numberFormat("0",round(clamp([HEART_RATE],0,240))) : "--")','clamp((clamp([HEART_RATE],0,240)-40)/110,0,1)','heart',True,'clamp([HEART_RATE],0,240)>0'),
    ('battery','numberFormat("0",[BATTERY_PERCENT])','clamp([BATTERY_PERCENT]/100,0,1)','battery',False,'1'),
    ('steps','numberFormat("0",[STEP_COUNT])','clamp([STEP_COUNT]/clamp([STEP_GOAL],1,1000000),0,1)','steps',True,'[STEP_GOAL]>0'),
    ('weather','([WEATHER.IS_AVAILABLE] && ![WEATHER.IS_ERROR] ? numberFormat("0°",[WEATHER.TEMPERATURE]) : "--")','0','weather',False,'0')]:
    b=cond(g,'show_'+side+'_'+name,f'[CONFIGURATION.instrument_{side}] == "{name}"')
    z=move_group(b,'Gauge_'+side+'_'+name,str(x-38),q('gaugeY')+'-38',76,76,scale=None if aod else q('gaugeScale'))
    if aod:
     icon_at(z,icon,38,26,accent,24);text2(z,38,50,65,25,17,ink,data,'small')
    else:
     if name!='weather':
      if ticked:
       for i in range(31):
        ang=222+i*9.2;linez=line(z,*posnum(ang,27 if i%5==0 else 30,38),*posnum(ang,34,38),dim,2.9,w=76,h=76)
        tr(linez.find('Stroke'),'color',f'({valid}) && ({ratio}) >= {i/30:.8f} ? {rgb(accent)} : {rgb(dim)}')
      else:
       arc(z,38,38,32,222,498,dim,5);arc(z,38,38,32,222,f'222+276*({ratio})',accent,5,valid)
      for rr,col in [(6.8,'#000000'),(4.8,accent)]:
       e=circ(z,38,38,rr,col,w=76,h=76,alpha=('1' if valid=='1' else f'(({valid}) ? 1 : 0)'));px,py=pos(f'222+276*({ratio})',32,38);tr(e,'x',px+'-'+str(rr));tr(e,'y',py+'-'+str(rr))
     text2(z,38,36,56 if name in ('steps','weather') else 42,32,19.5,ink,data,'index');icon_at(z,icon,38,66,accent,24)
  native_clock(g,240,331,142,52,38,mix(paper,cold,.65 if aod else 0))
data_slot()
# Compare/Default require one renderable subtree; generic validator accepts
# siblings but Wear OS renderers may ignore them. Identity-wrap all siblings
# using the nearest coordinate container, so no position or transform changes.
def normalize_condition_branches(node,w=480,h=480):
 if node.tag in ('Group','PartDraw','PartImage','PartText','ComplicationSlot','DigitalClock'):
  w=int(node.get('width',w));h=int(node.get('height',h))
 if node.tag in ('Compare','Default') and len(node)>1:
  children=list(node)
  for child in children:node.remove(child)
  g=group(node,'Branch_'+node.get('expression','default'),0,0,w,h)
  g.extend(children)
 for child in node:normalize_condition_branches(child,w,h)
normalize_condition_branches(W)
batch_static_draws(W)
ET.indent(W);(P/'res/raw/watchface.xml').write_text(ET.tostring(W,encoding='unicode'))
from xml.sax.saxutils import escape
(P/'res/values/strings.xml').write_text('<resources><string name="app_name">Turnpoint</string>'+''.join(f'<string name="{k}">{escape(v)}</string>' for k,v in names.items())+'</resources>')

# Migrate the historical scene before publication.
subprocess.run([sys.executable,str(Path(__file__).resolve().parents[2]/"tools/migrate-phone-data.py"),"Turnpoint","--root",str(P.parent)],check=True)
