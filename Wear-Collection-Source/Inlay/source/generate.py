#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import json, math, sys, xml.etree.ElementTree as E
from pathlib import Path
from PIL import Image
base=Path(sys.argv[1]);model=json.loads((base/'layout.json').read_text());rows=model['table'];widths=model['widths'];pairs=model['pairs'];steps=model['steps'];assets=base/'res/drawable-nodpi'
# Cropped masks retain their source coordinate offsets, reducing decoded memory.
bounds={}
for p in assets.glob('inlay_*.png'):
 im=Image.open(p).convert('RGBA');b=im.getbbox();assert b
 bounds[p.stem]=(b[0],b[1],b[2]-b[0],b[3]-b[1]);im.crop(b).save(p,optimize=True)
def num(n):
 if isinstance(n,str):return n
 return format(n,'.10g')
def N(p,tag,**attrs):return E.SubElement(p,tag,{k:num(v) for k,v in attrs.items()})
def G(p,name,**kw):return N(p,'Group',name=name,x=kw.pop('x',0),y=kw.pop('y',0),width=kw.pop('width',480),height=kw.pop('height',480),**kw)
def X(p,target,value):N(p,'Transform',target=target,value=value)
def ref(p,name,expr,default=0):
 q=N(p,'PartDraw',name='Math_'+name,x=0,y=0,width=480,height=480)
 ln=N(q,'Line',startX=0,startY=0,endX=0,endY=0);N(ln,'Stroke',color='#00000000',thickness=1,cap='BUTT');X(ln,'startX',expr);N(ln,'Reference',name=name,source='startX',defaultValue=default);return '[REFERENCE.'+name+']'
def cond(p,e):
 c=N(p,'Condition');N(N(c,'Expressions'),'Expression',name='yes').text=e;return N(c,'Compare',expression='yes'),N(c,'Default')
def choose(expr,values):
 if all(v==values[0] for v in values):return num(values[0])
 i=len(values)//2;return f'({expr}<{i}?{choose(expr,values[:i])}:{choose("("+expr+"-"+str(i)+")",values[i:])})'
def table(expr,items):
 if len(items)==1 or all(v==items[0][1] for _,v in items):return num(items[0][1])
 i=len(items)//2;return f'({expr}<{items[i][0]}?{table(expr,items[:i])}:{table(expr,items[i:])})'
def mix(a,b,t):return f'({a}+({b}-{a})*{t})'
def smooth(p,name,x,a,b):
 z=ref(p,name+'z',f'clamp(({x}-{a})/({b-a}),0,1)')
 return ref(p,name,f'{z}*{z}*(3-2*{z})')
def color(i):return '[CONFIGURATION.palette.'+str(i)+']'
def img(p,res,col,dx=0,dy=0):
 x,y,w,h=bounds[res];q=N(p,'PartImage',x=x+dx,y=y+dy,width=w,height=h,tintColor=col);N(q,'Image',resource=res)
def select(p,key,options,emit):
 # Balanced dispatch: one branch per level, not a linear inventory of bitmaps.
 if len(options)==1:
  g=G(p,"Asset",width=200,height=200);emit(g,options[0][1]);return
 i=len(options)//2;a,b=cond(p,f'{key}<{options[i][0]}');select(a,key,options[:i],emit);select(b,key,options[i:],emit)
def row_values(i,prop):
 values={}
 for minute,row in enumerate(rows):
  k=(row['at']+1)*100+(minute//60 if i<2 else minute%60)
  b=row['boxes'][i]
  v=widths.index(b['d']+'_'+num(b['w'])) if prop=='mask' else int(b['d']) if prop=='d' else b[prop]*180/math.pi if prop=='a' else b[prop]
  if k in values:assert abs(values[k]-v)<1e-8,(i,prop,k)
  values[k]=v
 return sorted(values.items())
def layout(p,prefix,m):
 ds=[ref(p,prefix+'d'+str(i),e) for i,e in enumerate([f'floor({m}/600)',f'floor({m}/60)%10',f'floor(({m}%60)/10)',f'{m}%10'])]
 at=ref(p,prefix+'at',':'.join([]) if False else ''.join(f'{d}=={j}?{i}:' for j in [0] for i,d in reversed(list(enumerate(ds))))+''.join(f'({d}==6||{d}==9)?{i}:' for i,d in reversed(list(enumerate(ds))))+''.join(f'{d}==8?{i}:' for i,d in reversed(list(enumerate(ds))))+'-1')
 keys=[ref(p,prefix+'hk',f'({at}+1)*100+floor({m}/60)'),ref(p,prefix+'mk',f'({at}+1)*100+{m}%60')]
 boxes=[]
 for i in range(4):
  b={k:ref(p,prefix+str(i)+k,table(keys[i//2],row_values(i,k))) for k in ['x','y','w','h','a','mask']}
  b['d']=ds[i];boxes.append(b)
 def pick(prop):return table(at,[(i,boxes[i][prop]) for i in range(4)])
 d=ref(p,prefix+'holder',f'{at}<0?0:{pick("d")}')
 h=ref(p,prefix+'holderh',f'{at}<0?0:{pick("h")}')
 a=ref(p,prefix+'holdera',f'{at}<0?0:{pick("a")}')
 off=ref(p,prefix+'off',f'{d}==8?.231:({d}==6?.16:({d}==9?-.16:0))')
 badge=[ref(p,prefix+'bx',f'{at}<0?240:{pick("x")}-sin({a}*0.0174532925199433)*{off}*{h}',240),ref(p,prefix+'by',f'{at}<0?240:{pick("y")}+cos({a}*0.0174532925199433)*{off}*{h}',240),ref(p,prefix+'br',f'{at}<0?46:({d}==0?50:({d}==8?30:36))',46)]
 return boxes,at,badge
w=E.Element('WatchFace',width='480',height='480',clipShape='CIRCLE')
N(w,'Metadata',key='CLOCK_TYPE',value='DIGITAL');N(w,'Metadata',key='PREVIEW_TIME',value='10:09:55')
cfg=N(w,'UserConfigurations'); pal=N(cfg,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
pals={'original':'#E6EDFF #A0B2FF #FFDE85 #3D2610','mint':'#E3FBC0 #87DFBD #FFB3A2 #44212B','rose':'#FFE1EC #FF90AB #FFF0A1 #402232','violet':'#D6C5FF #A2E2FF #FFCBBE #392433'}
pals.update({
    'saffron': '#FFF3D6 #FFB36A #BDEADF #1C4234',
    'arctic': '#E4FBFF #76D5E9 #DBD2FA #362B52',
    'stone': '#F4F2EA #B4B2AC #F8D575 #442F10',
})
for key,val in pals.items():N(pal,'ColorOption',id=key,displayName=key,colors=val)
mot=N(cfg,'ListConfiguration',id='motion',displayName='motion',defaultValue='animated')
for n in ['animated','still']:N(mot,'ListOption',id=n,displayName=n)
scene=N(w,'Scene',backgroundColor='#000000')
mathg=G(scene,'LayoutMath');minute=ref(mathg,'minute','[HOUR_0_23]*60+[MINUTE]',609)
curr,at,badge=layout(mathg,'c',minute)
# AOD shared current state never refers to seconds or milliseconds.
act=G(scene,'Active',alpha=255);N(act,'Variant',mode='AMBIENT',target='alpha',value=0)
live=G(act,'MotionMath');prev,oldat,oldbadge=layout(live,'p',ref(live,'prev',f'({minute}+1439)%1440'))
u=ref(live,'u','[CONFIGURATION.motion]=="still"?1:clamp(([SECOND]+[MILLISECOND]/1000)/.66,0,1)',1)
k=smooth(live,'k',u,.05,.81);st=smooth(live,'st',u,.66,1);settle=ref(live,'settle',f'sin(3.14159265358979*{st})')
front=ref(live,'front',f'{u}<.36?{oldat}:{at}')
motion=[]
for i in range(4):
 a,b=prev[i],curr[i];z=ref(live,'z'+str(i),f'clamp(({u}-{.035*(3-i)})/.84,0,1)')
 v=smooth(live,'v'+str(i),z,.107,.725);sv=smooth(live,'sv'+str(i),z,.68,1)
 cv=ref(live,'cv'+str(i),f'{a["d"]}!={b["d"]}&&{z}<1?sin(3.14159265359*{v}):0')
 sl=ref(live,'sl'+str(i),f'{a["d"]}!={b["d"]}&&{z}<1?sin(3.14159265359*{sv}):0')
 morph=ref(live,'morph'+str(i),f'{a["d"]}!={b["d"]}&&{v}>0&&{v}<1?1:0')
 # Quantize only contour samples; placement and badge motion stay continuous.
 frame=ref(live,'frame'+str(i),f'clamp(floor({v}*{steps}+.5),1,{steps-1})')
 pair=ref(live,'pair'+str(i),table(f'({a["d"]}*10+{b["d"]})',sorted((int(p),j) for j,p in enumerate(pairs))))
 res={prop:ref(live,'l'+str(i)+prop,mix(a[prop],b[prop],k)) for prop in ['x','y']}
 res['a']=ref(live,'l'+str(i)+'a',f'{mix(a["a"],b["a"],k)}+5.958761*{cv}')
 res['w']=ref(live,'l'+str(i)+'w',f'{mix(a["w"],b["w"],k)}*(1-.033*{sl})*({at}=={i}&&{morph}==0?1+.025*{settle}:1)')
 res['h']=ref(live,'l'+str(i)+'h',f'{mix(a["h"],b["h"],k)}*(1-.115*{cv}+.042*{sl})*({at}=={i}&&{morph}==0?1-.025*{settle}:1)')
 res['d']=ref(live,'l'+str(i)+'d',f'{v}<.5?{a["d"]}:{b["d"]}')
 res['mask']=ref(live,'l'+str(i)+'mask',f'{v}<.5?{a["mask"]}:{b["mask"]}')
 res['morph']=morph;res['frame']=ref(live,'l'+str(i)+'frame',f'{pair}*{steps-1}+{frame}-1');motion.append(res)
def digits(parent,bank,boxes,front,ambient=False):
 for i in range(4):
  j=ref(bank,('a' if ambient else 'r')+'order'+str(i),f'{front}<0?{i}:({i}==3?{front}:({i}>={front}?{i}+1:{i}))',i)
  def get(k):return ref(bank,('a' if ambient else 'r')+str(i)+k,table(j,[(n,b[k]) for n,b in enumerate(boxes)]))
  x,y,ww,hh,a,d,mask=[get(k) for k in ['x','y','w','h','a','d','mask']]
  # Parent rotates and scales around the centre of each normalized 200px master.
  g=G(parent,('Ambient' if ambient else 'Live')+'Digit'+str(i),width=200,height=200,pivotX=.5,pivotY=.5)
  for key,exp in [('x',x+'-100'),('y',y+'-100'),('scaleX',ww+'/160'),('scaleY',hh+'/160'),('angle',a)]:X(g,key,exp)
  # Colour follows row membership even when the receiving glyph is moved to front.
  col=G(g,'DigitColor',width=200,height=200)
  # TintColor transform is a WFF4 feature. Palette role is selected natively.
  def tinted(g,res,role=None):
   if role is not None:img(g,res,role);return
   img(g,res,color(0));X(g[-1],'tintColor',f'{j}<2?{color(0)}:{color(1)}')
  def normal(g):
   if ambient:
    select(g,mask,[(n,'inlay_halo_'+s.replace('.','p')) for n,s in enumerate(widths)],lambda p,r:img(p,r,'#000000'))
    select(g,mask,[(n,'inlay_aod_'+s.replace('.','p')) for n,s in enumerate(widths)],lambda p,r:tinted(p,r))
    select(g,d,[(n,'inlay_fill_'+str(n)) for n in range(10)],lambda p,r:img(p,r,'#000000'))
   else:
    select(g,mask,[(n,'inlay_halo_'+s.replace('.','p')) for n,s in enumerate(widths)],lambda p,r:img(p,r,'#000000'))
    select(g,d,[(n,'inlay_fill_'+str(n)) for n in range(10)],lambda p,r:tinted(p,r))
  if ambient:normal(col)
  else:
   yes,no=cond(col,get('morph')+'==1')
   select(yes,get('frame'),[(n*(steps-1)+v-1,f'inlay_m_{s}_{v}') for n,s in enumerate(pairs) for v in range(1,steps)],lambda p,r:(img(p,r+'_halo','#000000'),tinted(p,r+'_fill')))
   normal(G(no,'Normal',width=200,height=200))
digits(act,live,motion,front)
aod=G(scene,'Ambient',alpha=0);N(aod,'Variant',mode='AMBIENT',target='alpha',value=255)
abank=G(aod,'AmbientMath');digits(aod,abank,curr,at,True)
# Badge moves between exact source anchors along the original hop trajectory.
t=smooth(live,'travel',u,.04,.8);hop=ref(live,'hop',f'sin(3.14159265358979*{t})')
bx=ref(live,'bx',f'{mix(oldbadge[0],badge[0],t)}+{hop}*({badge[1]}-{oldbadge[1]})*.19')
by=ref(live,'by',f'{mix(oldbadge[1],badge[1],t)}-{hop}*abs({badge[0]}-{oldbadge[0]})*.23')
br=ref(live,'br',f'{mix(oldbadge[2],badge[2],t)}*(1-.14*{hop}+.045*{settle})')
distance=ref(live,'dist',f'({badge[0]}-{oldbadge[0]})*({badge[0]}-{oldbadge[0]})+({badge[1]}-{oldbadge[1]})*({badge[1]}-{oldbadge[1]})')
twist=ref(live,'twist',f'({oldbadge[0]}>{badge[0]}?-36:36)*({distance}>3600?2:1)*({t}+{settle}*.045)')
def calendar(parent,bank,values,angle,ambient):
 x,y,r=values
 g=G(parent,('Ambient' if ambient else 'Live')+'Badge',width=124,height=124,pivotX=.5,pivotY=.5)
 for key,exp in [('x',x+'-62'),('y',y+'-62'),('scaleX',r+'/50'),('scaleY',r+'/50')]:X(g,key,exp)
 shell=G(g,'BadgeShell',width=124,height=124,pivotX=.5,pivotY=.5)
 if not ambient:X(shell,'angle',angle)
 img(shell,'inlay_badge_halo','#000000')
 if ambient:img(shell,'inlay_badge_fill','#000000');img(shell,'inlay_badge_outline',color(2))
 else:img(shell,'inlay_badge_fill',color(2))
 long=smooth(bank,'ambLong' if ambient else 'liveLong',r,37,44)
 weekday=G(g,'Weekday',width=124,height=124);X(weekday,'alpha',f'255*{long}')
 select(weekday,'[DAY_OF_WEEK]',[(i+1,'inlay_week_'+str(i)) for i in range(7)],lambda p,n:img(p,n,color(2 if ambient else 3),12,30))
 day=G(g,'Day',width=124,height=124);X(day,'y',f'11.25*{long}')
 # Size interpolation between the full calendar and small counter style.
 scale=G(day,'DaySize',width=124,height=124,pivotX=.5,pivotY=.5)
 X(scale,'scaleX',f'1-.1282051282*{long}');X(scale,'scaleY',f'1-.1282051282*{long}')
 select(scale,'[DAY]',[(i,'inlay_day_'+str(i)+'_0') for i in range(1,32)],lambda p,n:img(p,n,color(2 if ambient else 3),12,32))
calendar(act,live,[bx,by,br],twist,False);calendar(aod,abank,badge,'0',True)
# The original geometry was sampled at all 1,440 minutes and seven
# points per minute transition. These strips are always outside the dial ink.
# Empty default providers and ambient hiding preserve the original face.
def provider_slot(id, label, x, y, width, height, font_size, ranged=False):
    supported = 'SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY' if ranged else 'SHORT_TEXT MONOCHROMATIC_IMAGE EMPTY'
    slot = N(scene, 'ComplicationSlot', slotId=id, displayName=label, x=x, y=y,
             width=width, height=height, supportedTypes=supported, isCustomizable='TRUE')
    N(slot, 'DefaultProviderPolicy', defaultSystemProvider='EMPTY', defaultSystemProviderType='EMPTY')
    N(slot, 'BoundingRoundBox', x=0, y=0, width=width, height=height, cornerRadius=height//2)
    N(slot, 'Variant', mode='AMBIENT', target='alpha', value=0)
    types = [('SHORT_TEXT', '[COMPLICATION.TEXT]')]
    if ranged:
        types.append(('RANGED_VALUE', 'textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'))
    for typ, expr in types:
        c = N(slot, 'Complication', type=typ)
        pt = N(c, 'PartText', x=0, y=0, width=width, height=height)
        txt = N(pt, 'Text', align='CENTER', maxLines=1, isAutoSize='TRUE')
        font = N(txt, 'Font', family='SYNC_TO_DEVICE', size=font_size, color=color(0))
        tpl = N(font, 'Template')
        tpl.text = '%s'
        N(tpl, 'Parameter', expression=expr)
    c = N(slot, 'Complication', type='MONOCHROMATIC_IMAGE')
    im = N(c, 'PartImage', x=(width-20)//2, y=(height-20)//2, width=20, height=20, tintColor=color(0))
    N(im, 'Image', resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
    N(slot, 'Complication', type='EMPTY')
provider_slot(1, 'provider', 210, 9, 60, 24, 12, True)
provider_slot(2, 'provider_bottom', 198, 443, 84, 26, 14, True)
provider_slot(3, 'provider_left', 13, 224, 50, 30, 12)
provider_slot(4, 'provider_right', 417, 224, 50, 30, 12)
E.indent(w);E.ElementTree(w).write(base/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
# Independent fixture values from original studio layout, not from the WFF lookup.
contract=E.Element('WffContract',version='1')
for m in [0,1,9,59,60,123,235,359,479,599,609,610,611,670,671,676,678,679,680,719,720,779,880,999,1099,1199,1319,1379,1439]:
 for ambient in [False,True]:
  mode='Ambient' if ambient else 'Live';row=rows[m];q=N(contract,'Scenario',id=f'{m}-{mode}',mode='AMBIENT' if ambient else 'ACTIVE',time=f'{m//60:02}:{m%60:02}:55.000',date='2026-12-29',zone='UTC')
  N(q,'Visible',select="//*[@name='Active']",count=int(not ambient));N(q,'Visible',select="//*[@name='Ambient']",count=int(ambient))
  order=[i for i in range(4) if i!=row['at']]+([row['at']] if row['at']>=0 else [])
  for i,j in enumerate(order):
   b=row['boxes'][j];selector=f"//*[@name='{mode}Digit{i}']"
   for name,val in [('x',b['x']-100),('y',b['y']-100),('scaleX',b['w']/160),('scaleY',b['h']/160),('angle',b['a']*180/math.pi)]:
    N(q,'Attribute',select=selector,target=name,equals=val,epsilon=.0001)
  bd=row['date']
  for name,val in [('x',bd['x']-62),('y',bd['y']-62),('scaleX',bd['r']/50)]:
   N(q,'Attribute',select=f"//*[@name='{mode}Badge']",target=name,equals=val,epsilon=.0001)
# Motion samples from the unmodified concept's calendar trajectory; test the
# real generated WFF at hops, holder changes and midnight, not just endpoints.
def smooth_num(x,a,b):
 z=min(1,max(0,(x-a)/(b-a)));return z*z*(3-2*z)
for m in [0,610,611,671,676,680,720,144-1]:
 for ms in [100,330,600]:
  a,b=rows[(m-1)%1440]['date'],rows[m]['date'];u=min(1,ms/660)
  t=smooth_num(u,.04,.8);hop=math.sin(math.pi*t);settle=math.sin(math.pi*smooth_num(u,.66,1))
  x=a['x']+(b['x']-a['x'])*t+hop*(b['y']-a['y'])*.19
  y=a['y']+(b['y']-a['y'])*t-hop*abs(b['x']-a['x'])*.23
  r=(a['r']+(b['r']-a['r'])*t)*(1-.14*hop+.045*settle)
  q=N(contract,'Scenario',id=f'hop-{m}-{ms}',mode='ACTIVE',time=f'{m//60:02}:{m%60:02}:00.{ms:03}',date='2026-12-29',zone='UTC')
  for name,val in [('x',x-62),('y',y-62),('scaleX',r/50)]:
   N(q,'Attribute',select="//*[@name='LiveBadge']",target=name,equals=val,epsilon=.0001)
E.indent(contract);E.ElementTree(contract).write(base/'source/verity-contract.xml',encoding='utf-8',xml_declaration=True)
print('Generated WFF:',(base/'res/raw/watchface.xml').stat().st_size,'bytes')
