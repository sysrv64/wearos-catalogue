"""Native Skyfold WFF4; original asset extraction preserves physical split-flap art."""
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
import xml.etree.ElementTree as E
import sys,math,json
from xml.sax.saxutils import escape
P=Path(sys.argv[1]).resolve()
def N(p,t,**a):return E.SubElement(p,t,{k:str(v) for k,v in a.items()})
def tr(p,target,value):N(p,'Transform',target=target,value=value)
def group(p,name,x=0,y=0,w=480,h=480,**a):return N(p,'Group',name=name,x=x,y=y,width=w,height=h,**a)
def cond(p,name,expr):
 c=N(p,'Condition');N(N(c,'Expressions'),'Expression',name=name).text=expr;return N(c,'Compare',expression=name)
def image(p,r,x,y,w,h,tint=None,**a):
 q=N(p,'PartImage',x=x,y=y,width=w,height=h,**a)
 if tint:q.set('tintColor',tint)
 N(q,'Image',resource=r);return q
def text(p,x,y,w,h,size,color,fmt,exprs,letter=0,align='CENTER',font='skyfold_regular',upper=False):
 q=N(p,'PartText',x=x,y=y,width=w,height=h)
 t=N(q,'Text',align=align,maxLines=1,isAutoSize='TRUE')
 f=N(t,'Font',family=font,size=size,color=color,letterSpacing=letter)
 if upper:f=N(f,'Upper')
 a=N(f,'Template');a.text=fmt
 for e in exprs:N(a,'Parameter',expression=e)
 return q
def line(p,x1,y1,x2,y2,col,thick,w=480,h=480):
 q=N(p,'PartDraw',x=0,y=0,width=w,height=h);l=N(q,'Line',startX=x1,startY=y1,endX=x2,endY=y2);N(l,'Stroke',color=col,thickness=thick,cap='BUTT');return q
def rect(p,x,y,w,h,r,color):
 q=N(p,'PartDraw',x=x,y=y,width=w,height=h);N(N(q,'RoundRectangle',x=0,y=0,width=w,height=h,cornerRadiusX=r,cornerRadiusY=r),'Fill',color=color);return q
W=E.Element('WatchFace',width='480',height='480');N(W,'Metadata',key='CLOCK_TYPE',value='DIGITAL');N(W,'Metadata',key='PREVIEW_TIME',value='10:08:10')
U=N(W,'UserConfigurations');labels={'app_name':'Skyfold'}
pal=N(U,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original');labels['palette']='Palette'
for k,title,colors in [
    ('original', 'Original', '#F0F7FF #FFFFFF #BBCCD9 #889CB0 #A5B8CB'),
    ('warm', 'Warm', '#FFF5DC #FFF1D8 #E2D2B5 #AE9D80 #CEC0A5'),
    ('ice', 'Ice', '#DBF5FF #E7FBFF #B3DDEB #7899B0 #94C6DA'),
    ('dusk', 'Dusk', '#F6EEFF #FFF6FF #D1C2E2 #A28AB5 #C5AECF'),
    ('sage', 'Sage', '#EFFAE8 #F9FFF2 #C2D9B8 #8DAA87 #B0C6A7'),
    ('rose', 'Rose', '#FFF0F6 #FFF8F8 #E3C4D2 #AF8C9E #D1AEBF'),
    ('graphite', 'Graphite', '#F4F6F7 #FFFFFF #C7CDD2 #929AA3 #AAB3BB'),
]:
 labels[k]=title;N(pal,'ColorOption',id=k,displayName=k,colors=colors)
def cfg(id,title,default,opts):
 labels[id]=title;c=N(U,'ListConfiguration',id=id,displayName=id,defaultValue=default)
 for k,l in opts:labels[k]=l;N(c,'ListOption',id=k,displayName=k)
cfg('weather_view','Weather view','current',[('current','Current weather'),('forecast','Three-hour forecast')])
cfg('motion','Motion','full',[('full','Flip and weather motion'),('still','Reduced motion')])
labels['provider']='Optional complication'
S=N(W,'Scene',backgroundColor='#000000')
active=group(S,'Active');N(active,'Variant',mode='AMBIENT',target='alpha',value=0)
ambient=group(S,'Ambient',alpha=0);N(ambient,'Variant',mode='AMBIENT',target='alpha',value=255)
for g in [active,ambient]:N(g,'Localization',locales='en_US',calendar='GREGORIAN')
full='[CONFIGURATION.motion] == "full"'
fore='[CONFIGURATION.weather_view] == "forecast"'
def source(f,key):return '[WEATHER.'+('HOURS.3.' if f else '')+key+']'
def art_conditions(f):
 c=source(f,'CONDITION');day=source(f,'IS_DAY');available=source(f,'IS_AVAILABLE')
 wet=f'({c} == 4 || {c} == 6 || {c} == 9 || {c} == 10 || {c} == 12)'
 clear=f'({c} == 1 || {c} == 8 || {c} == 14)'
 # All 16 documented enum values, and any future values, are exhaustive:
 # rain / clear-day / clear-night / neutral scene, unknown/data-unavailable.
 return [(0,f'{available} && {clear} && {day}'),(1,f'{available} && {wet}'),(2,f'{available} && {clear} && !{day}'),(3,f'{available} && !{wet} && !{clear} && {c} != 0'),(4,f'!{available} || {c} == 0')]
def weather_branch(g,f,name):
 return group(g,name) if name=='AmbientCurrent' else cond(g,name,fore if f else '!('+fore+')')
# Separate backdrop and weather foreground so clouds overlap the clock exactly as
# in the original source. No forecast values are accessed before availability.
for f in [False,True]:
 b=weather_branch(active,f,'ForecastBackdrop' if f else 'CurrentBackdrop')
 for k,c in art_conditions(f):image(cond(b,'sky_'+str(k),c),'sky_'+str(k if k<3 else 1),0,0,480,480)
def date(g,aod):
 text(g,84,48,312,34,23.91,'[CONFIGURATION.palette.3]' if aod else '[CONFIGURATION.palette.0]','%s %02d %s',['[DAY_OF_WEEK_S]','[DAY]','[MONTH_S]'],188/2048,upper=True)
date(active,False);date(ambient,True)
def choices(parent,key,value,count,x,y,w,h,prefix,tint=None):
 c=N(parent,'Condition');expr=N(c,'Expressions')
 for i in range(count):
  n=key+str(i);N(expr,'Expression',name=n).text=f'{value} == {i}'
  # Compare branches are emitted after all Expressions.
 for i in range(count):
  b=N(c,'Compare',expression=key+str(i));image(b,prefix+f'{i:02d}',x,y,w,h,tint)
def shade(p,upper,amount):
 im=image(p,'shade_upper' if upper else 'shade_lower',0,0,192,84)
 tr(im,'alpha',f'round(255*clamp({amount},0,1))')
def flaps(parent,hour):
 x=142 if hour else 338;now='[HOUR_0_23]' if hour else '[MINUTE]';count=24 if hour else 60
 old=f'(({now}+{count-1})%{count})'
 delay='.085' if hour else '0'
 t=f'clamp(([SECOND_MILLISECOND]-{delay})/.64,0,1)'
 f=f'({t}*{t}*(3-2*{t}))'
 z=f'cos(rad(180*{f}))'
 change=f'{full} && [SECOND_MILLISECOND] < {".725" if hour else ".64"}'+(' && [MINUTE] == 0' if hour else '')
 image(parent,'card_stack',x-120,80,240,216)
 still=cond(parent,'rest','!('+change+')')
 choices(still,'rest_top',now,count,x-96,98,192,84,'upper_');choices(still,'rest_bottom',now,count,x-96,182,192,84,'lower_')
 flip=cond(parent,'flipping',change)
 # Fixed upper new and lower old artwork while the physical leaf turns over.
 up=group(flip,'NewUpper',x-96,98,192,84);choices(up,'new_upper',now,count,0,0,192,84,'upper_');shade(up,True,f'.35*clamp({z},0,1)')
 low=group(flip,'OldLower',x-96,182,192,84);choices(low,'old_lower',old,count,0,0,192,84,'lower_');shade(low,False,f'.5*(1-abs({z}))')
 for upper in [True,False]:
  b=cond(flip,'forward' if upper else 'reverse',f'{z} > .002' if upper else f'{z} < -.002')
  stretch=z if upper else '-('+z+')'
  q=group(b,'UpperLeaf' if upper else 'LowerLeaf',x-96,98 if upper else 182,192,84,pivotX=.5,pivotY=1 if upper else 0)
  tr(q,'scaleX',f'1+.036*(1-{stretch})');tr(q,'scaleY',stretch)
  choices(q,'leaf',old if upper else now,count,0,0,192,84,'upper_' if upper else 'lower_')
  shade(q,upper,('.21' if upper else '.32')+f'*(1-{stretch})')
 image(parent,'card_hinge',x-96,172,192,20)
for h in [True,False]:flaps(active,h)
for x,h in [(142,True),(338,False)]:
 image(ambient,'ambient_card',x-96,99,192,166)
 choices(ambient,'digits_'+str(x),'[HOUR_0_23]' if h else '[MINUTE]',24 if h else 60,x-96,102,192,160,'ambient_','[CONFIGURATION.palette.2]')
# AOD is static and always uses the current observation, not the forecast.
for k,c in art_conditions(False):
  image(cond(ambient,'ambient_art_'+str(k),c),'ambient_scene_'+str(k) if k<3 else 'ambient_neutral',0,248,480,90)
def cloud(p,id,x,y,w,h,shift):
 q=image(p,'cloud_'+id,round(x-w/2),round(y-h/2),w,h)
 # Original 16-second sinusoidal drift, or the exact still phase t=10.
 d='(5*sin(rad([SECONDS_IN_DAY]*22.5+[MILLISECOND]*.0225)))'
 tr(q,'x',f'round({x-w/2}+{shift}*({full} ? {d} : -3.5355339059))')
def rand(i):
 u=math.sin(i*456.781+87.33)*43758.5453;return u-math.floor(u)
def showers(p):
 image(cond(p,'still_rain','!('+full+')'),'rain_still',0,235,480,140)
 q=cond(p,'moving_rain',full)
 # Bounded native rain streaks: only visible in its source fade interval.
 for i in range(172):
  a=rand(i+87);x=rand(i+12)*515;y=f'(({rand(i)*480:.8f}+([SECONDS_IN_DAY]+[MILLISECOND]/1000)*{94+a*150:.8f})%480)'
  b=cond(q,'rain_'+str(i),f'{y} >= 235 && {y} <= 362')
  g=group(b,'Drop_'+str(i),0,0,5,15)
  tr(g,'x',f'round({x:.8f}-{y}*.08-2)');tr(g,'y',f'round({y})')
  tr(g,'alpha',f'round(255*clamp(({y}-244)/40,0,1)*clamp((358-{y})/27,0,1)*{a*.6:.8f})')
  line(g,2,0,0,8*a+5,'#C7E9FF',.7+a*.6,5,15)
def info(g,f,aod):
 current=source(f,'IS_AVAILABLE');temp=source(f,'TEMPERATURE');name=source(f,'CONDITION_NAME')
 col='[CONFIGURATION.palette.4]' if aod else '[CONFIGURATION.palette.1]'
 # Local weather unit is supplied by Wear OS; indicate C/F alongside the
 # current/forecast label rather than substituting fabricated city/location.
 tempbox=cond(g,'has_temp',current)
 text(tempbox,141,351,88,72,71.74,col,'%d°',[temp],-62/2048)
 missing=cond(g,'no_temp','!'+current)
 text(missing,141,351,88,72,71.74,col,'%s',['"--"'],-62/2048)
 line(g,238,362,238,412,'#73FFFFFF',1)
 label='"IN 3 HRS"' if f else '"CURRENT"'
 # Real provider text may use scripts outside the source Roboto outline subset.
 unit='[WEATHER.TEMPERATURE_UNIT] == 1 ? "C" : ([WEATHER.TEMPERATURE_UNIT] == 2 ? "F" : "")'
 text(tempbox,257,358,112,30,24.61,col,'%s %s',[label,unit],32/2048,'START')
 text(missing,257,358,112,30,24.61,col,'%s',[label],32/2048,'START')
 text(tempbox,257,385,115,30,18.85,'#8394A4' if aod else '#C7D8E8','%s',[name],0,'START','SYNC_TO_DEVICE')
 text(missing,257,385,115,30,18.85,'#8394A4' if aod else '#C7D8E8','%s',['"NO DATA"'],0,'START')
 # Keep available cached readings but explicitly mark refresh errors.
 stale=cond(g,'stale_weather',current+' && [WEATHER.IS_ERROR]')
 text(stale,257,412,112,18,15,'#E8B66E','%s',['"STALE"'],0,'START')
# Current and forecast select identical art. Resolve the source in the guard,
# rather than duplicating 172 independent rain particles and cloud motion.
art=group(active,'SharedWeatherFront')
current_conditions=art_conditions(False);forecast_conditions=art_conditions(True)
for (k,c),(fk,fc) in zip(current_conditions,forecast_conditions):
 assert k==fk
 if k==4:continue
 b=cond(art,'weather_'+str(k),f'(!({fore}) && ({c})) || (({fore}) && ({fc}))')
 if k==0:
  image(b,'sun',134,193,176,176)
  cloud(b,'day_small',179,304,95,46,.4);cloud(b,'day_large',268,302,159,79,1)
 elif k in (1,3):
  cloud(b,'rain_a',211,291,152,82,-1);cloud(b,'rain_b',259,279,171,82,1);cloud(b,'rain_c',237,300,136,56,-1)
  if k==1:showers(b)
 elif k==2:
  image(b,'moon',162,206,152,152);cloud(b,'night',268,312,136,53,1)
for f in [False,True]:
 g=weather_branch(active,f,'ForecastFront' if f else 'CurrentFront')
 info(g,f,False)
info(ambient,False,True)
# Native optional provider above date; disabled/EMPTY is literally invisible.
slot=N(S,'ComplicationSlot',slotId=0,displayName='provider',x=184,y=20,width=112,height=25,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
N(slot,'BoundingRoundBox',x=0,y=0,width=112,height=25,cornerRadius=12)
N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
N(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
for typ in ['SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY']:
 b=N(slot,'Complication',type=typ)
 if typ=='EMPTY':continue
 rect(b,0,0,112,25,12,'#DD101C29')
 if typ=='MONOCHROMATIC_IMAGE':image(b,'[COMPLICATION.MONOCHROMATIC_IMAGE]',47,3,19,19,'[CONFIGURATION.palette.0]')
 else:
  image(b,'[COMPLICATION.MONOCHROMATIC_IMAGE]',5,3,19,19,'[CONFIGURATION.palette.0]')
  e='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else 'textLength([COMPLICATION.TEXT]) > 0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'
  text(b,25,0,85,25,15,'[CONFIGURATION.palette.0]','%s',[e],0,'CENTER','SYNC_TO_DEVICE')
normalize_tree(W);E.indent(W)
(P/'res/raw/watchface.xml').write_text(E.tostring(W,encoding='unicode'))
(P/'res/values/strings.xml').write_text('<resources>'+''.join(f'<string name="{k}">{escape(v)}</string>' for k,v in labels.items())+'</resources>\n')
