from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
import math,json,xml.etree.ElementTree as E
from metric_slot import build_metric_slot
root=Path(__file__).resolve().parent.parent
# Canonical live XML must never be overwritten by the historical manual-time generator.
if (root/"res/raw/watchface.xml").is_file():
    raise SystemExit("Canonical runtime XML exists; regenerate assets with generate-assets.py, not the historical scene generator.")
def el(p,t,**attrs):return E.SubElement(p,t,{k:str(v) for k,v in attrs.items()})
def cond(p,exprs):
 c=el(p,'Condition');x=el(c,'Expressions')
 for i,e in enumerate(exprs):el(x,'Expression',name='v'+str(i)).text=e
 return [el(c,'Compare',expression='v'+str(i)) for i in range(len(exprs))]
def ref(p,name,expression,default=0):
 # Native Reference publishes a numeric Transform value, invisible under the OLED layer.
 q=el(p,'Line',startX=0,startY=239,endX=0,endY=241);el(q,'Stroke',color='#000000',thickness=1)
 el(q,'Transform',target='startX',value=expression);el(q,'Reference',name=name,source='startX',defaultValue=default)
 return '[REFERENCE.'+name+']'
def img(p,name,x,y,w,h,color=None,**kw):
 a=el(p,'PartImage',x=x,y=y,width=w,height=h,**kw)
 if color:a.set('tintColor',color)
 el(a,'Image',resource=name);return a
def tr(q,target,value,animate=None):
 e=el(q,'Transform',target=target,value=value)
 if animate:el(e,'Animation',duration=animate,interpolation='EASE_IN_OUT')
def group(p,name,ambient=None):
 a=el(p,'Group',name=name,x=0,y=0,width=480,height=480,alpha=0 if ambient else 255)
 if ambient is not None:el(a,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
 return a
def text(p,x,y,w,h,color,fmt,args):
 a=el(p,'PartText',x=x,y=y,width=w,height=h);t=el(a,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE');f=el(t,'Font',family='googlesans_medium',size=28,color=color);z=el(f,'Template');z.text=fmt
 for e in args:el(z,'Parameter',expression=e)
 return a
def mix(a,b,t):
 return '#'+''.join(f'{math.floor(int(a[i:i+2],16)+(int(b[i:i+2],16)-int(a[i:i+2],16))*t+.5):02X}' for i in (1,3,5))
r=E.Element('WatchFace',width='480',height='480');el(r,'Metadata',key='CLOCK_TYPE',value='DIGITAL');el(r,'Metadata',key='PREVIEW_TIME',value='10:09:00')
cfg=el(r,'UserConfigurations');st=E.Element('resources');el(st,'string',name='app_name').text='Passage';el(st,'string',name='palette').text='Palette'
palette=el(cfg,'ColorConfiguration',id='palette',displayName='palette',defaultValue='lemongrass')
for ident,title,colors in [
    ('lemongrass', 'Lemongrass', ['#F3F6E9', '#D6ED89', '#AECAB7', '#38463C']),
    ('iris', 'Iris', ['#F2F3FA', '#B7D8FF', '#D3BFF5', '#333E50']),
    ('coral', 'Coral', ['#FFF0EB', '#FFB6A3', '#B9D9DD', '#503D38']),
    ('sage', 'Sage', ['#F4FAE7', '#B5DCA0', '#A9DBC6', '#344A39']),
    ('violet', 'Violet', ['#F6F0FF', '#D3BCFF', '#E7B9C9', '#453850']),
    ('glacier', 'Glacier', ['#E8F7FE', '#8FD9ED', '#B7CDE5', '#2A4355']),
    ('sunset', 'Sunset', ['#FFF4D7', '#FFCF83', '#E7B9A6', '#54402B']),
]:
 el(st,'string',name='palette_'+ident).text=title
 el(palette,'ColorOption',id=ident,displayName='palette_'+ident,colors=' '.join(colors[:3]+[mix(colors[3],colors[1],.23),mix(colors[3],'#A9B697',.23)]))
def config(ident,title,opts,default):
 c=el(cfg,'ListConfiguration',id=ident,displayName='setting_'+ident,defaultValue=default)
 el(st,'string',name='setting_'+ident).text=title
 for k,v in opts:
  el(c,'ListOption',id=k,displayName=ident+'_'+k);el(st,'string',name=ident+'_'+k).text=v
config('route','Route near departure',[('on','Show planned route'),('off','Clock only')],'on')
config('departure_hour','Departure: hour (24h)',[(f'h{i}',f'{i:02d}') for i in range(24)],'h10')
# WFF4 provides list choices, not a time picker. Two small lists preserve all 60
# minutes without a 60-item native editor wheel; labels describe the sum.
config('departure_minute_tens','Departure: minutes (10s)',[(f't{i}',f'{i:02d}') for i in range(0,60,10)],'t20')
config('departure_minute_ones','Departure: + minutes',[(f'u{i}',f'+{i}') for i in range(10)],'u3')
walk_options=[3,5,8,10,12,15,20,25,30,40,45,60];lead_options=[5,10,12,15,20,25,30,40,45];buffer_options=[0,2,5,10,15]
config('walk','Walk time',[(f'w{i}',f'{i} min') for i in walk_options],'w8')
config('lead','Prep window',[(f'l{i}',f'{i} min') for i in lead_options],'l12')
config('buffer','Boarding buffer',[(f'b{i}',f'{i} min') for i in buffer_options],'b0')
config('gait','Walk animation',[('moving','Animated walker'),('still','Static walker')],'moving')
config('metric_icon','Metric icon',[('provider','Provider icon'),('generic','Generic metric icon'),('hidden','Hide text-metric icon')],'provider')
el(st,'string',name='metric_name').text='Optional metric'
el(st,'string',name='metric_top').text='Top optional metric'
E.indent(st);(root/'res/values/strings.xml').write_text(E.tostring(st,encoding='unicode'))
scene=el(r,'Scene',backgroundColor='#000000')
def lookup(key,prefix,values,default=None):
 if default is None:default=values[-1]
 # An unknown or missing option falls back to the authored default.
 return '('+' '.join(f'[CONFIGURATION.{key}] == "{prefix}{i}" ? {i} :' for i in values if i!=default)+f' {default})'
refs=el(scene,'PartDraw',x=0,y=0,width=480,height=480)
train=ref(refs,'train',f'60*{lookup("departure_hour","h",list(range(24)),10)} + {lookup("departure_minute_tens","t",list(range(0,60,10)),20)} + {lookup("departure_minute_ones","u",list(range(10)),3)}',623)
walk=ref(refs,'walk',lookup('walk','w',walk_options,8),8)
lead=ref(refs,'lead',lookup('lead','l',lead_options,12),12)
buf=ref(refs,'buffer',lookup('buffer','b',buffer_options,0),0)
until=ref(refs,'until',f'({train} - ([HOUR_0_23]*60 + [MINUTE]) + 1440) % 1440',14)
leave=ref(refs,'leave',f'({train}-{walk}-{buf}+1440)%1440',615)
shown=f'([CONFIGURATION.route] == "on" && {until}>0 && {until}<={walk}+{buf}+{lead})'
bounds=json.loads((root/'source/pair_bounds.json').read_text())
def tinted(p,name,x,y,w,h,color,alpha=None):
 q=img(p,name,x,y,w,h,color)
 if alpha is not None:tr(q,'alpha',alpha)
 return q
def pair_clock(p,aod):
 for row,expr in [(0,'([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12])'),(1,'[MINUTE]')]:
  ink=('#B7BDB6' if row==0 else '#A9B697') if aod else ('[CONFIGURATION.palette.0]' if row==0 else '[CONFIGURATION.palette.1]')
  cx_active=264 if row==0 else 216;cy_active=137 if row==0 else 343;cy_rest=153 if row==0 else 327
  for i,c in enumerate(cond(p,[f'{expr} == {i}' for i in range(24 if row==0 else 60)])):
   name=('night' if aod else 'pair')+'_'+str(i);l,t,R,B=bounds[name];q=img(c,name,cx_active-114+l,cy_active-72+t,R-l,B-t,ink)
   tr(q,'x',f'{shown} ? {cx_active-114+l} : {240-114+l}',None if aod else '0.7')
   tr(q,'y',f'{shown} ? {cy_active-72+t} : {cy_rest-72+t}',None if aod else '0.7')
def smooth(v):return f'(({v})*({v})*(3-2*({v})))'
half=109+25*math.pi+8
def route_xy(distance,direction):
 ang=f'clamp(({distance}-109)/50,0,1.57079632679)'
 rx=f'240 {direction} (clamp({distance},0,109) + 50*sin({ang}))'
 ry=f'240 {direction} (50*(1-cos({ang}))+clamp({distance}-109-78.53981634,0,200))'
 return rx,ry
def move_badge(q,x,y,w,h,animate=False):
 tr(q,'x',f'({x})-{w/2}', '0.9' if animate else None);tr(q,'y',f'({y})-{h/2}', '0.9' if animate else None)
for aod in [False,True]:
 g=group(scene,'Ambient' if aod else 'Active',aod);pair_clock(g,aod)
 route=cond(g,[shown])[0]
 # Native local time; only active image position depends on seconds. AOD freezes at whole minutes.
 remain=f'{until}' if aod else f'clamp({until}-[SECOND]/60.0,0,1440)'
 before=f'clamp(({remain}-{walk}-{buf})/{lead},0,1)'
 walking=f'clamp(({walk}+{buf}-{remain})/{walk},0,1)'
 take=f'clamp(({walk}+{buf}-{remain})/0.28,0,1)'
 arrive=f'clamp(({walking}-0.855)/0.145,0,1)'
 # Publish numeric references from black helper geometry scoped in the mode group.
 # All are values only; no user-visible black marks on the OLED scene.
 d=el(route,'PartDraw',x=0,y=0,width=480,height=480)
 suffix='n' if aod else 'a'
 bef=ref(d,'before_'+suffix,before,0.5);wlk=ref(d,'walking_'+suffix,walking,0)
 tk=ref(d,'take_'+suffix,smooth(take),0);ar=ref(d,'arrival_'+suffix,smooth(arrive),0)
 lime='#A9B697' if aod else '[CONFIGURATION.palette.1]';mint='#82958D' if aod else '[CONFIGURATION.palette.2]';muted='[CONFIGURATION.palette.4]' if aod else '[CONFIGURATION.palette.3]'
 # Curves and preparation overlay exactly from source paths.
 tinted(route,'left_'+suffix,75,176,172,72,lime)
 done=cond(route,[f'{until}<={walk}+{buf}'])[0];tinted(done,'left_'+suffix,75,176,172,72,muted)
 prep=cond(route,[f'{until}>{walk}+{buf}'])[0]
 for i,c in enumerate(cond(prep,[f'round({bef}*20)=={i}' for i in range(21)])):tinted(c,'dash_'+suffix+'_'+str(i),75,176,172,72,muted)
 tinted(route,'right_'+suffix,233,233,174,72,mint);tinted(route,'right_'+suffix,233,233,174,72,lime,f'255*{tk}')
 # Source home cursor travels parametrized by true route distance. Hidden in ambient.
 if not aod:
  dist=f'30+({half-70})*{bef}';x,y=route_xy(dist,'-')
  q=el(prep,'Group',name='HomeCursor',x=100,y=210,width=28,height=28);move_badge(q,x,y,28,28,True);tr(q,'alpha',f'255*clamp({bef}/0.063,0,1)');img(q,'cursor_cut',0,0,28,28);img(q,'cursor_dot',0,0,28,28,'[CONFIGURATION.palette.0]')
 # Leave-by node and home badge.
 node_alpha=f'255*{tk}'
 if aod: q=img(route,'node_n',229,229,22,22);tr(q,'alpha',node_alpha)
 else:
  q=el(route,'Group',name='LeaveNode',x=229,y=229,width=22,height=22);tr(q,'alpha',node_alpha);img(q,'node_disc',0,0,22,22,lime);img(q,'node_center',0,0,22,22)
 if aod:
  img(route,'home_n_l',47,148,68,68);q=img(route,'home_n_m',47,148,68,68);tr(q,'alpha',node_alpha)
 else:
  img(route,'badge_disc',47,148,68,68,lime);q=img(route,'badge_disc',47,148,68,68,mint);tr(q,'alpha',node_alpha);img(route,'home_icon',47,148,68,68)
 # Home label: original glyph asset for N min and Now, actual configured time once walking.
 for i,c in enumerate(cond(prep,[f'clamp(ceil({remain}-{walk}-{buf}),-1440,45) == {i}' for i in range(1,46)]),1):tinted(c,'count_'+str(i),60,111,82,32,lime)
 nowexp=f'{until} == {walk}+{buf}' + ('' if aod else ' && [SECOND] < 17')
 nowc=cond(route,[nowexp])[0];tinted(nowc,'now',60,111,82,32,lime)
 leftc=cond(route,[f'{until} <= {walk}+{buf} && !({nowexp})'])[0]
 text(leftc,60,105,80,42,mint,'%s:%s',(f'numberFormat("00", floor({leave}/60))',f'numberFormat("00", {leave}%60)'))
 text(route,340,333,80,42,mint,'%s:%s',(f'numberFormat("00", floor({train}/60))',f'numberFormat("00", {train}%60)'))
 # Train badge arrival cross-fades source lime disc above mint.
 if aod:
  img(route,'train_n_m',365,264,68,68);q=img(route,'train_n_l',365,264,68,68);tr(q,'alpha',f'255*{ar}')
 else:
  img(route,'badge_disc',365,264,68,68,mint);q=img(route,'badge_disc',365,264,68,68,lime);tr(q,'alpha',f'255*{ar}');img(route,'train_icon',365,264,68,68)
 # Articulated original walker. Movement maps normalized walk progress along the real curved-path parameter.
 dist=f'({half})*(0.68*{wlk}+0.24*{ar})';x,y=route_xy(dist,'+')
 walk_visible=cond(route,[f'{ar}<0.999'])[0]
 def adjust(q):
  move_badge(q,x,y,64,64,not aod);tr(q,'scaleX',f'1-{ar}');tr(q,'scaleY',f'1-{ar}')
 if aod:
  q=img(walk_visible,'walker_n',208,208,64,64);adjust(q)
 else:
  q=el(walk_visible,'Group',name='WalkingBadge',x=208,y=208,width=64,height=64,pivotX=0.5,pivotY=0.5);adjust(q)
  img(q,'walker_cut',0,0,64,64);img(q,'walker_disc',0,0,64,64,lime)
  moving,still=cond(q,[f'{until}<={walk}+{buf} && {wlk}>0 && [CONFIGURATION.gait]=="moving"',f'!({until}<={walk}+{buf} && {wlk}>0 && [CONFIGURATION.gait]=="moving")'])
  a=el(moving,'PartAnimatedImage',x=0,y=0,width=64,height=64)
  seq=el(a,'SequenceImages',frameRate=8,thumbnail='gait_00')
  for i in range(16):el(seq,'Image',resource='gait_'+str(i).zfill(2))
  el(a,'AnimationController',play='ON_VISIBLE',repeat='TRUE',resumePlayBack='TRUE')
  img(still,'gait_00',0,0,64,64)
build_metric_slot(scene,0,182,426,116,28,'metric_name','SYNC_TO_DEVICE','[CONFIGURATION.palette.1]','#A9B697','#314535','#253128')
# Above the hour masks (y >= 65) and home label (y >= 105).
build_metric_slot(scene,1,182,26,116,28,'metric_top','SYNC_TO_DEVICE','[CONFIGURATION.palette.1]','#A9B697','#314535','#253128',hide_missing_icon=True)
normalize_tree(r);E.indent(r);(root/'res/raw/watchface.xml').write_text(E.tostring(r,encoding='unicode'))

# Migration is mandatory if reconstructing the scene from art sources.
import subprocess as _live_subprocess
_live_subprocess.run([_wff_sys.executable,str(root.parent/"tools/migrate-phone-data.py"),"Passage"],check=True)
