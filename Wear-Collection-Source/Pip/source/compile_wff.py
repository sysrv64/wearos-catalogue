#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile Pip's original continuous equations into native WFF. No runtime code."""
import math, argparse
from pathlib import Path
import xml.etree.ElementTree as E
ROOT=Path(__file__).resolve().parents[1]
TAU=math.tau
def F(x):return f'{x:.12f}'.rstrip('0').rstrip('.') or '0'
def N(p,t,**attrs):return E.SubElement(p,t,{k:str(v) for k,v in attrs.items()})
def tr(p,t,v):N(p,'Transform',target=t,value=v)
def g(p,n,x=0,y=0,w=480,h=480,**kw):return N(p,'Group',name=n,x=x,y=y,width=w,height=h,**kw)
def pd(p,n,x=0,y=0,w=480,h=480,**kw):return N(p,'PartDraw',name=n,x=x,y=y,width=w,height=h,**kw)
def image(p,n,res,x,y,w,h,tint=None):
 q=N(p,'PartImage',name=n,x=x,y=y,width=w,height=h,**({'tintColor':tint} if tint else {}))
 N(q,'Image',resource=res);return q
def when(p,n,expr):
 c=N(p,'Condition');N(N(c,'Expressions'),'Expression',name=n).text=expr
 return N(c,'Compare',expression=n)
def select(p,expr,values,prefix,x,y,w,h,tint=None):
 vals=list(values)
 def tree(parent,lo,hi):
  if hi-lo==1:
   v=vals[lo];image(parent,prefix+str(v),prefix+str(v),x,y,w,h,tint);return
  mid=(lo+hi)//2
  c=N(parent,'Condition');ex=N(c,'Expressions')
  N(ex,'Expression',name='lt').text=f'({expr})<{vals[mid]}'
  tree(N(c,'Compare',expression='lt'),lo,mid)
  tree(N(c,'Default'),mid,hi)
 tree(p,0,len(vals))
def fill(p,n,x,y,w,h,color,stroke=None):
 e=N(pd(p,n),'Ellipse',x=x,y=y,width=w,height=h)
 if stroke is None:N(e,'Fill',color=color)
 else:N(e,'Stroke',color=color,thickness=stroke)
 return e
def R(n): return f'[REFERENCE.pip{n}]'
def ramp(t,a,b):
 u=f'clamp((({t})-({a}))/(({b})-({a})),0,1)'
 return f'({u}*{u}*(3-2*{u}))'
def deg(e):return f'({e})*{F(180/math.pi)}'
def rgba(i):return f'[CONFIGURATION.palette.{i}]'
def ref(p,n,expr):
 q=N(pd(p,'Math_'+n,0,0,1,1),'Line',startX=0,startY=0,endX=0,endY=0)
 N(q,'Stroke',color='#00000000',thickness=1,cap='BUTT')
 tr(q,'startX',expr)
 N(q,'Reference',name='pip'+n,source='startX',defaultValue=0)
 return R(n)
def sprite(p,n,res,w,h,px,py,ox=None,oy=None,angle=None,scale=None,alpha=None):
 ox=w/2 if ox is None else ox;oy=h/2 if oy is None else oy
 # Whole-number base positions avoid zero-size placeholder issues; exact live
 # coordinate and pivot are in the Transform values.
 q=g(p,n,0,0,w,h,pivotX=F(ox/w),pivotY=F(oy/h))
 tr(q,'x',f'({px})-{F(ox)}');tr(q,'y',f'({py})-{F(oy)}')
 if angle is not None:tr(q,'angle',deg(angle))
 if scale is not None:tr(q,'scaleX',scale);tr(q,'scaleY',scale)
 im=image(q,n+'Image',res,0,0,w,h)
 # Apply alpha on the leaf PartImage instead of the Group to avoid saveLayer overhead.
 if alpha is not None:tr(im,'alpha',alpha)
 return q
def digits(p,aod):
 pref='Ambient' if aod else 'Active'
 clock=g(p,pref+'Clock')
 keys=['floor([HOUR_0_23]/10)','[HOUR_0_23]%10','floor([MINUTE]/10)','[MINUTE]%10']
 for j,(key,a) in enumerate(zip(keys,[-.776,-.273,.273,.776])):
  q=g(clock,pref+'Digit'+str(j),0,0,76,82,pivotX='0.5',pivotY='0.5')
  ae=f'({F(a)}+({keys[0]}==1?0.067:0))' if not j else F(a)
  tr(q,'x',f'240+sin({ae})*179-38')
  tr(q,'y',f'240-cos({ae})*179-41')
  tr(q,'angle',deg(f'({ae})*0.85'))
  select(q,key,range([3,10,6,10][j]),f'pip_digit_{int(aod)}_',0,0,76,82,rgba(2 if aod else 0))
 for j,y in enumerate([51,82]):
  fill(clock,pref+'Colon'+str(j),231.2,y-8.8,17.6,17.6,rgba(3 if aod else 1))
 return clock
W=E.Element('WatchFace',width='480',height='480')
N(W,'Metadata',key='CLOCK_TYPE',value='DIGITAL')
N(W,'Metadata',key='PREVIEW_TIME',value='18:29:54')
C=N(W,'UserConfigurations')
palettes=[('original','#FFF9E6 #FFDD67 #B3C2BF #B99456'),('moonlight','#EAF8FF #AED7FF #ADBFC8 #829FBF'),('mint','#E7FFE9 #A7F7C9 #A5CABB #7EAB97')]
palettes.extend([
    ('rose', '#FFF1F8 #F8B7D2 #C9ACBC #B97C9A'),
    ('tide', '#E8FEFF #6EDBD8 #A0C7CA #52969A'),
    ('lavender', '#F5EDFF #CCB7FB #B9B0D1 #927CB4'),
    ('apricot', '#FFF4DE #FFC58C #CFC0A6 #A8865F'),
])
P=N(C,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
for name,colors in palettes:N(P,'ColorOption',id=name,displayName=name,colors=colors)
M=N(C,'ListConfiguration',id='motion',displayName='motion',defaultValue='animated')
for name in ['animated','still']:N(M,'ListOption',id=name,displayName=name)
scene=N(W,'Scene',backgroundColor='#000000')
active=g(scene,'Active',alpha=255);N(active,'Variant',mode='AMBIENT',target='alpha',value=0)
calc=g(active,'LiveMath')
T=ref(calc,'time','[CONFIGURATION.motion]=="animated"?([SECONDS_IN_DAY]+[MILLISECOND]/1000):30')
t=ref(calc,'sec',f'{T}%60')
rise=ref(calc,'rise',ramp(t,57.3,60));drop=ref(calc,'drop',ramp(t,0,2.7))
up=ref(calc,'up',f'{rise}+1-{drop}')
flight=ref(calc,'flight',f'{rise}>0?1:({drop}<1?-1:0)')
reach=ref(calc,'reach',f'sin({F(math.pi)}*{up})')
edge=ref(calc,'edge',f'{t}<30?{t}:60-{t}')
blink1=ref(calc,'blinkone',f'1-{ramp(f"abs({t}%5-3)",.035,.16)}')
blink2=ref(calc,'blinktwo',f'1-{ramp(edge,.24,.52)}')
blink=ref(calc,'blink',f'{blink1}>{blink2}?{blink1}:{blink2}')
rock=ref(calc,'rock',f'0.06*sin({T}*{F(TAU)}/5)')
bob=ref(calc,'bob',f'4*sin({T}*{F(TAU)}/4)')
x=ref(calc,'x',f'241+sin({T}*{F(TAU)}/6)*5')
hx=ref(calc,'hx',f'{x}-6+6*{flight}*{reach}')
hy=ref(calc,'hy',f'249+{bob}+20*{up}')
by=ref(calc,'by',f'374+{bob}')
px=ref(calc,'px',f'{x}+(240-{x})*{up}+{flight}*(160*{reach}+22*sin({F(TAU)}*{up}))')
py=ref(calc,'py',f'{by}+(82-{by})*{up}-12*{reach}-14*sin(({up}-0.55)*{F(math.pi)})*{reach}+24*{ramp(up,.65,.85)}*(1-{ramp(up,.85,1)})')
radius=ref(calc,'radius',f'33+(8.8-33)*{ramp(up,0,.82)}')
d=ref(calc,'rollover',f'{edge}*5')
flare=ref(calc,'flare',f'exp(-{d}*{d})')
phase=ref(calc,'wavephase',f'(({T}/3)%1)')
waveidx=ref(calc,'waveidx',f'(({T}%{F(10*math.pi)})*40/{F(10*math.pi)})')
image(active,'Water','pip_water',0,0,480,480)
for j in range(5):
 a=f'({j}+{phase})/5'
 # Scale a fixed Ellipse inside a single rotated PartDraw instead of mutating path
 # geometry or allocating a 600x600 Group saveLayer on every frame.
 rp=pd(active,'RippleStroke'+str(j),-21,147,506,392,pivotX='0.5',pivotY='0.5',angle=F(-.22*180/math.pi))
 tr(rp,'scaleX',f'(264+({a})*238)/502')
 tr(rp,'scaleY',f'(158+({a})*230)/388')
 tr(rp,'alpha',f'255*sin({F(math.pi)}*({a}))')
 e=N(rp,'Ellipse',x=2,y=2,width=502,height=388)
 N(e,'Stroke',color='#38A3FBD9',thickness='1.8')
for j in range(22):
 fx=f'{F(240+math.cos(j*5.6+.18)*201)}+sin(0.9*{T}+{j})*4'
 fy=f'{F(282+math.sin(j*5.6)*152)}+4*cos({j}+1.2*{T})'
 sprite(active,'Firefly'+str(j),'pip_firefly',32,32,fx,fy,scale=f'(3+cos({j}+1.7*{T}))/4',alpha=f'255*(0.65+0.35*cos({T}*2+{j}))')
image(active,'Vignette','pip_vignette',0,0,480,480)
digits(active,False)
sprite(active,'BodyShadow','pip_body_shadow',360,302,x,'337')
sprite(active,'Body','pip_body',264,328,f'{x}+12',f'420+{bob}',angle=f'{rock}+0.13')
sprite(active,'HeadShadow','pip_head_shadow',204,86,f'{hx}+4',f'{hy}+86')
head=sprite(active,'Head','pip_head',288,224,hx,hy,144,111,angle=f'-0.086+{rock}+0.12*{flight}*{reach}')
for side in [-1,1]:
 label='Left' if side<0 else 'Right'
 eye=g(head,label+'Eye',144+side*56-20,80,40,44,pivotX='0.5',pivotY='0.5')
 tr(eye,'y',f'80-{up}*4')
 closed=when(eye,'closed',f'1-{blink}<0.16')
 image(closed,label+'Closed','pip_eye_closed',0,0,40,44)
 open_=g(when(eye,'open',f'1-{blink}>=0.16'),label+'Open',0,0,40,44,pivotX='0.5',pivotY='0.5')
 tr(open_,'scaleY',f'1-{blink}')
 image(open_,label+'EyeBase','pip_eye_base',0,0,40,44)
 iris=g(open_,label+'Pupil',0,0,40,44)
 tr(iris,'x',f'{flight}*{reach}*2.8')
 image(iris,label+'Iris','pip_eye_iris',0,0,40,44)
 image(open_,label+'EyeLid','pip_eye_lid',0,0,40,44)
sprite(active,'MinuteFlash','pip_flare',136,136,'240','82',alpha=f'255*{flare}')
sprite(active,'Pearl','pip_pearl',174,174,px,py,scale=f'{radius}/33')
sprite(active,'PearlHalo','pip_pearl_halo',194,194,px,py)
for side in [-1,1]:
 label='Left' if side<0 else 'Right'
 sprite(active,label+'Paw','pip_paw',84,116,f'{x}+({side})*(52+{reach}*24+{up}*10)',f'{by}+27-{reach}*33-{up}*8',angle=f'-({side})*(0.49-0.35*{reach})+{rock}')
# Crossfade the two source-derived neighbouring wave strips. At exact wrap
# 39→0, the fractional weight falls back to zero without a discontinuity.
for j in [0,1]:
 q=g(active,'WaterFront'+str(j),0,400,480,80)
 frac=f'({waveidx}-floor({waveidx}))'
 tr(q,'alpha',f'255*{frac}' if j else f'255*(1-{frac})')
 select(q,f'(floor({waveidx})+{j})%40',range(40),'pip_wave_',0,0,480,80)
ambient=g(scene,'Ambient',alpha=0);N(ambient,'Variant',mode='AMBIENT',target='alpha',value=255)
digits(ambient,True)
image(ambient,'SleepingOtter','pip_ambient_otter',105,150,270,170)
fill(ambient,'SleepingPearl',216,341,48,48,'#AD8E5F',1.7)
# Optional provider in the tiny space below the colon and above Pip's head.
# EMPTY default preserves pixel-exact original composition. Hide during the
# minute toss and in AOD so active pearl effects and sleeping art stay clear.
slot=N(scene,'ComplicationSlot',slotId='1',name='top_data',displayName='top_data',
       x=210,y=110,width=60,height=22,supportedTypes='SHORT_TEXT MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
N(slot,'BoundingRoundBox',x=0,y=0,width=60,height=22,cornerRadius=11)
N(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
clear='[CONFIGURATION.motion]=="still" || ([SECOND_MILLISECOND]>=2.7 && [SECOND_MILLISECOND]<=57.3)'
short=N(slot,'Complication',type='SHORT_TEXT')
q=g(when(short,'clear',clear),'OptionalText',0,0,60,22)
ptext=N(q,'PartText',x=0,y=0,width=60,height=22)
font=N(N(ptext,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE'),'Font',family='SYNC_TO_DEVICE',size=13,color=rgba(0))
N(font,'Template').text='%s'
N(font.find('Template'),'Parameter',expression='[COMPLICATION.TEXT]')
mono=N(slot,'Complication',type='MONOCHROMATIC_IMAGE')
q=g(when(mono,'clear',clear),'OptionalIcon',0,0,60,22)
image(q,'ProviderIcon','[COMPLICATION.MONOCHROMATIC_IMAGE]',20,1,20,20,rgba(0))
N(slot,'Complication',type='EMPTY')

E.indent(W)
parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,default=ROOT/'res/raw/watchface.xml')
E.ElementTree(W).write(parser.parse_args().output,encoding='utf-8',xml_declaration=True)
