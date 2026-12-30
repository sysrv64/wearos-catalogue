#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Translate the original Floret's live vector geometry into WFF4.

Only the pen-outline contour is sampled (48 intervals over 1.16 seconds).
Hands, spark bearing, size and offset retain continuous time and native transforms.
"""
import math
import json
import sys
import xml.etree.ElementTree as ET
from PIL import Image
from pathlib import Path

base = Path(sys.argv[1])
model = json.loads((base / 'model.json').read_text())
steps, samples = model['steps'], model['samples']
profiles = {int(k): v for k, v in model['profiles'].items()}
# The platform's official decoder budget counts all conditional assets. Keep
# steady and ambient geometry at native 480-unit precision, but trim and
# supersample the 1.16-second transient masks to fit the 100 MB active budget.
# Placement retains the exact original crop in the dial's coordinate space.
MORPH_SCALE = .78
morph_bounds = {}
for path in sorted((base / 'res/drawable-nodpi').glob('bloom_m*.png')):
    with Image.open(path) as source:
        mask = source.convert('RGBA')
    x0, y0, x1, y1 = mask.getbbox()
    x0, y0 = max(0, x0-2), max(0, y0-2)
    x1, y1 = min(mask.width, x1+2), min(mask.height, y1+2)
    width, height = x1-x0, y1-y0
    mask = mask.crop((x0,y0,x1,y1)).resize(
        (round(width*MORPH_SCALE),round(height*MORPH_SCALE)),Image.Resampling.LANCZOS)
    mask.save(path,optimize=True)
    morph_bounds[path.stem] = (74+x0,74+y0,width,height,mask.width,mask.height)
DEG = math.pi / 180
RAD = 180 / math.pi
PALETTES = {
    'original': ('Violet', '#B19AFB #E6DEFF #FFEA98 #342068'),
    'peony': ('Peony', '#FF88B5 #FFD6E8 #E3FB98 #57173A'),
    'mint': ('Mint', '#64D9AC #C2FFED #FFF0AD #0E4434'),
    'apricot': ('Apricot', '#FFAB78 #FFDCC7 #B5F8F1 #742F23'),
    'glacier': ('Glacier', '#85C8F2 #E1F2FF #FFE2AC #194263'),
    'matcha': ('Matcha', '#B5D983 #EFF7D3 #FFC7D9 #344616'),
    'dusk': ('Dusk', '#BFADC9 #F5E9F8 #FBD7A7 #46334E'),
    'ochre': ('Ochre', '#EAC372 #FFF1CE #AEDCFD #5C3B0A'),
}
def num(x):
    return x if isinstance(x, str) else format(x, '.10g')

def N(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: num(v) for k, v in attrs.items()})

def G(parent, name, **attrs):
    return N(parent, 'Group', name=name, x=attrs.pop('x', 0),
             y=attrs.pop('y', 0), width=attrs.pop('width',480),
             height=attrs.pop('height',480), **attrs)

def X(parent, target, expr):
    N(parent, 'Transform', target=target, value=expr)

def ref(parent, name, expr, default=0):
    p = N(parent, 'PartDraw', name='Math_' + name, x=0,y=0,width=480,height=480)
    d = N(p, 'Line', startX=0,startY=0,endX=0,endY=0)
    N(d, 'Stroke', color='#00000000',thickness=1,cap='BUTT')
    X(d,'startX',expr)
    N(d,'Reference',name=name,source='startX',defaultValue=default)
    return '[REFERENCE.' + name + ']'

def cond(p, expr):
    c = N(p, 'Condition')
    N(N(c,'Expressions'),'Expression',name='yes').text = expr
    return N(c,'Compare',expression='yes'),N(c,'Default')

def choose(p,expr,items,emit):
    # Balanced dispatch, so only one contour image branch is visible.
    if len(items)==1:
        emit(p,items[0][1]); return
    i=len(items)//2
    a,b=cond(p,f'{expr}<{items[i][0]}')
    choose(a,expr,items[:i],emit); choose(b,expr,items[i:],emit)

def table(expr,items):
    if len(items)==1:
        return num(items[0][1])
    i=len(items)//2
    return f'({expr}<{items[i][0]}?{table(expr,items[:i])}:{table(expr,items[i:])})'

def color(role):
    return f'[CONFIGURATION.palette.{role}]'

def image(p,name,x,y,width,height,col):
    q=N(p,'PartImage',x=x,y=y,width=width,height=height,tintColor=col)
    N(q,'Image',resource=name)

def morph_image(p,name,col):
    x,y,w,h,sw,sh=morph_bounds[name]
    # Declare the real texture dimensions; the native scale places that
    # texture back onto its original cropped coordinate extent.
    q=N(p,'PartImage',x=x,y=y,width=sw,height=sh,pivotX=0,pivotY=0,
        scaleX=w/sw,scaleY=h/sh,tintColor=col)
    N(q,'Image',resource=name)

def draw(p):
    return N(p,'PartDraw',x=0,y=0,width=480,height=480)

def line(p,x,y,u,v,col,thick):
    q=N(p,'Line',startX=x,startY=y,endX=u,endY=v)
    N(q,'Stroke',color=col,thickness=thick,cap='ROUND')

def circle(p,x,y,r,col):
    q=N(p,'Ellipse',x=x-r,y=y-r,width=2*r,height=2*r)
    N(q,'Fill',color=col)

def smooth(p,name,x,lo,hi):
    z=ref(p,name+'z',f'clamp(({x}-{lo})/{hi-lo},0,1)')
    return ref(p,name,f'{z}*{z}*(3-2*{z})')

def radius(p,prefix,n,angle):
    # One folded half-lobe coordinate serves both profiles. At x=0 the
    # leading lobe begins; at x=d both shapes meet in the same valley.
    # Fold, then dispatch by interval BEFORE selecting its static hour
    # coefficients. This is exactly the old piecewise-linear interpolant
    # but no longer expands two full hour/interval trees at every lookup.
    a=ref(p,prefix+'a',f'clamp({angle},0,180)')
    norm=ref(p,prefix+'norm',f'{a}*{n}/180')
    pos=ref(p,prefix+'pos',f'clamp(abs(({norm}+1)%2-1)*{samples},0,{samples})')
    def half(variant):
        lines=[]
        for i in range(samples):
            ms=[];bs=[]
            for k,rows in profiles.items():
                y0,y1=rows[variant][i:i+2]
                slope=y1-y0
                ms.append((k,slope));bs.append((k,y0-slope*i))
            lines.append((i,f'(({table(n,ms)})*{pos}+({table(n,bs)}))'))
        # Keep the source expressions bounded without sacrificing any sample.
        # The block limit is a generator detail, not a time quantization.
        blocks=[]
        for j in range(0,len(lines),16):
            block=ref(p,prefix+f'profile{variant}block{j//16}',table(pos,lines[j:j+16]),123)
            blocks.append((j,block))
        return table(pos,blocks)
    return ref(p,prefix+'radius',f'{norm}<=1?{half(0)}:{half(1)}',123)

w=ET.Element('WatchFace',width='480',height='480',clipShape='CIRCLE')
N(w,'Metadata',key='CLOCK_TYPE',value='ANALOG')
N(w,'Metadata',key='PREVIEW_TIME',value='10:09:22')
cfg=N(w,'UserConfigurations')
pal=N(cfg,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
for k,(_,colors) in PALETTES.items():
    N(pal,'ColorOption',id=k,displayName=k,colors=colors)
mot=N(cfg,'ListConfiguration',id='motion',displayName='motion',defaultValue='animated')
for k in ('animated','still'):N(mot,'ListOption',id=k,displayName=k)
scene=N(w,'Scene',backgroundColor='#000000')
bank=G(scene,'ClockMath')
n=ref(bank,'hourCount','[HOUR_0_11]==0?12:[HOUR_0_11]',10)
prev=ref(bank,'previousHour',f'{n}<1.5?12:{n}-1',9)
hour0=ref(bank,'hourMinute','[HOUR_0_11]*30+[MINUTE]/2.0',304.5)
minute0=ref(bank,'minuteBase','[MINUTE]*6.0',54)
active=G(scene,'Active',alpha=255)
N(active,'Variant',mode='AMBIENT',target='alpha',value=0)
mathg=G(active,'MotionMath')
elapsed=ref(mathg,'elapsed','[SECOND]+[MILLISECOND]/1000.0',22.5)
hour=ref(mathg,'hourAngle',f'{hour0}+{elapsed}/120',304.6875)
minute=ref(mathg,'minuteAngle',f'{minute0}+{elapsed}/10',56.25)
second=ref(mathg,'secondAngle',f'{elapsed}*6',135)
progress=ref(mathg,'progress','[CONFIGURATION.motion]=="still"?1:clamp(([MINUTE]*60+[SECOND]+[MILLISECOND]/1000.0)/1.16,0,1)',1)
frame=ref(mathg,'frame',f'clamp(floor({progress}*{steps}+.5),0,{steps})',steps)
t=ref(mathg,'contourPhase',f'{frame}/{steps}.0',1)
ease=ref(mathg,'contourEase',f'{t}*{t}*(3-2*{t})',1)
relative=ref(mathg,'sparkBearing',f'abs(({elapsed}*(6-1/120.0)-{hour0}+900)%360-180)',169.6875)
amount=ref(mathg,'lobeAmount',f'{prev}+({n}-{prev})*{ease}',10)
adjacent=ref(mathg,'adjacent',f'{n}>1?1:0',1)
old_angle=ref(mathg,'oldAngle',f'{adjacent}>0?clamp({relative}*{amount}/{prev},0,180):{relative}',169.6875)
new_angle=ref(mathg,'newAngle',f'{adjacent}>0?clamp({relative}*{amount}/{n},0,180):{relative}',169.6875)
r_old=radius(mathg,'old',prev,old_angle)
r_new=radius(mathg,'new',n,new_angle)
# The original adjacent-lobe overshoot and noon contraction.
edge=ref(mathg,'edge',f'{r_old}*(1-{ease})+{r_new}*{ease}+({adjacent}>0?sin({t}*3.14159265359)*sin({t}*8.79645943005)*3*{relative}/180:-sin({ease}*3.14159265359)*9*(1-cos({relative}*{DEG}))/2)',123)
edge_ramp=smooth(mathg,'edgeInset',edge,123,160)
spark_r=ref(mathg,'sparkRadius',f'{edge}+9*(1-{edge_ramp})',132)
separation=ref(mathg,'separation',f'abs(({elapsed}*5.9-{minute0}+900)%360-180)*{DEG}*{spark_r}',90)
spark_size=smooth(mathg,'sparkScale',separation,6,29)
def ticks(parent,ambient):
    g=G(parent,'HourMarkers',alpha=184 if ambient else 255)
    q=draw(g)
    for i in range(12):
        a=i*math.tau/12
        r=204
        if i%3==0:
            x=240+203*math.sin(a);y=240-203*math.cos(a)
            image(g,'bloom_num'+str(i),x-40,y-26,80,52,color(1))
        else:
            circle(q,240+r*math.sin(a),240-r*math.cos(a),5.5 if ambient else 8,color(1))
def hour_shape(parent,ambient):
    g=G(parent,'HourAlignedFlower',pivotX=.5,pivotY=.5)
    X(g,'angle',hour0 if ambient else hour)
    def stable(p,n0):image(p,'bloom_'+('a' if ambient else 'h')+str(n0),74,74,332,332,color(0))
    if ambient:
        choose(g,n,[(i,i) for i in range(1,13)],stable)
    else:
        # Both endpoints use the stable masks. Intermediate masks match the
        # original cubic interpolation including the twelve-to-one reset.
        starting,other=cond(g,f'{frame}<1')
        choose(starting,prev,[(i,i) for i in range(1,13)],stable)
        settled,transition=cond(other,f'{frame}>={steps}')
        choose(settled,n,[(i,i) for i in range(1,13)],stable)
        def morph(p,i):
            choose(p,frame,[(j,j) for j in range(1,steps)],
                lambda dest,j:morph_image(dest,f'bloom_m{i}_{j}',color(0)))
        choose(transition,n,[(i,i) for i in range(1,13)],morph)
    q=draw(g)
    if ambient:
        line(q,240,240,240,112,color(0),26)
        line(q,240,240,240,112,'#000000',18)
    else:
        line(q,240,240,240,112,color(3),28)
def minute_hand(parent,ambient):
    g=G(parent,'MinuteHand',pivotX=.5,pivotY=.5)
    X(g,'angle',minute0 if ambient else minute)
    q=draw(g)
    if ambient:line(q,240,240,240,79,'#000000',17)
    line(q,240,240,240,79,color(2),9 if ambient else 17)
    circle(q,240,240,16 if ambient else 21,color(2))
    circle(q,240,240,7 if ambient else 8,'#000000' if ambient else color(3))
ticks(active,False)
hour_shape(active,False)
spark=G(active,'Spark',x=215,y=215,width=50,height=50,pivotX=.5,pivotY=.5,alpha=255)
X(spark,'x',f'215+sin({second}*{DEG})*{spark_r}')
X(spark,'y',f'215-cos({second}*{DEG})*{spark_r}')
X(spark,'scaleX',spark_size);X(spark,'scaleY',spark_size)
X(spark,'angle',f'0.085*sin(4*{second}*{DEG})*{RAD}')
X(spark,'alpha',f'{spark_size}>0.0142857143?255:0')
image(spark,'spark_halo',0,0,50,50,'#000000')
image(spark,'spark_fill',0,0,50,50,color(2))
minute_hand(active,False)
amb=G(scene,'Ambient',alpha=0);N(amb,'Variant',mode='AMBIENT',target='alpha',value=255)
ticks(amb,True);hour_shape(amb,True);minute_hand(amb,True)
# Two optional compact data positions replace the 2 and 8 o'clock dots
# only when the owner selects a provider. Empty and ambient retain original.
for slot,i,lab in [(1,2,'provider_upper'),(2,8,'provider_lower')]:
    a=i*math.tau/12;x=240+204*math.sin(a);y=240-204*math.cos(a)
    ww,hh=42,30
    sl=N(scene,'ComplicationSlot',slotId=str(slot),displayName=lab,x=round(x-ww/2),
        y=round(y-hh/2),width=ww,height=hh,
        supportedTypes='SHORT_TEXT MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
    N(sl,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
    N(sl,'BoundingRoundBox',x=0,y=0,width=ww,height=hh,cornerRadius=15)
    N(sl,'Variant',mode='AMBIENT',target='alpha',value=0)
    def background(q):
        p=N(q,'PartDraw',x=0,y=0,width=ww,height=hh)
        rr=N(p,'RoundRectangle',x=0,y=0,width=ww,height=hh,cornerRadiusX=15,cornerRadiusY=15)
        N(rr,'Fill',color='#000000')
    c=N(sl,'Complication',type='SHORT_TEXT');background(c)
    t=N(N(c,'PartText',x=0,y=0,width=ww,height=hh),'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
    t=N(N(t,'Font',family='SYNC_TO_DEVICE',size=14,color=color(1)),'Template')
    t.text='%s';N(t,'Parameter',expression='[COMPLICATION.TEXT]')
    c=N(sl,'Complication',type='MONOCHROMATIC_IMAGE');background(c)
    image(c,'[COMPLICATION.MONOCHROMATIC_IMAGE]',9,3,24,24,color(1))
    N(sl,'Complication',type='EMPTY')
ET.indent(w)
ET.ElementTree(w).write(base/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
