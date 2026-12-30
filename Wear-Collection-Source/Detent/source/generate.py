#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Native Detent scene; all time is local native WFF data."""
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
import xml.etree.ElementTree as E
import json
ROOT=Path(__file__).resolve().parent.parent
G=json.loads((ROOT/'source/geometry.json').read_text())
PALETTES=['carbon','atlantic','moss']
def el(p,tag,**attrs):
 return E.SubElement(p,tag,{k:str(v) for k,v in attrs.items()})
def tf(p,target,value): return el(p,'Transform',target=target,value=value)
def group(p,name,**attrs):
 return el(p,'Group',name=name,x=attrs.pop('x',0),y=attrs.pop('y',0),width=attrs.pop('width',480),height=attrs.pop('height',480),**attrs)
def image(p,name,angle=None,pivot=(240,240),origin=(0,0)):
 x,y,w,h=G[name]
 attrs={'x':x-origin[0], 'y':y-origin[1], 'width':w, 'height':h}
 if angle is not None:
  px=(pivot[0]-x)/w;py=(pivot[1]-y)/h
  assert 0<=px<=1 and 0<=py<=1, (name,px,py)
  attrs.update(pivotX=f'{px:.12f}',pivotY=f'{py:.12f}')
 node=el(p,'PartImage',**attrs)
 if angle is not None:tf(node,'angle',angle)
 el(node,'Image',resource=name)
 return node
def palette(p,draw):
 cond=el(p,'Condition'); ex=el(cond,'Expressions')
 for i,k in enumerate(PALETTES):el(ex,'Expression',name=f'p{i}').text=f'[CONFIGURATION.palette] == "{k}"'
 for i,k in enumerate(PALETTES):draw(el(cond,'Compare',expression=f'p{i}'),i)
def frames(p,prefix,index,n,origin=(0,0)):
 cond=el(p,'Condition'); ex=el(cond,'Expressions')
 for i in range(n):el(ex,'Expression',name=f'f{i}').text=f'({index}) == {i}'
 for i in range(n):image(el(cond,'Compare',expression=f'f{i}'),prefix+str(i),origin=origin)
def active(p,name):
 g=group(p,name,alpha=255);el(g,'Variant',mode='AMBIENT',target='alpha',value=0);return g
def ambient(p,name):
 g=group(p,name,alpha=0);el(g,'Variant',mode='AMBIENT',target='alpha',value=255);return g
u='([MILLISECOND]/1000.0)'
def ramp(a,b):
 v=f'clamp(({u}-{a})/({b}-{a}),0.0,1.0)'
 return f'({v}*{v}*(3.0-2.0*{v}))'
phase=ramp('0.858','0.954')
lift=f'({ramp("0.760","0.858")}-{ramp("0.954","1.0")})'
beat=f'(72.0*sin(rad(720.0*{u})))'
train=f'([HOUR_0_23]*3600+[MINUTE]*60+[SECOND]+{phase})'
mark=f'(([SECOND]+{phase})*6.0)'
hour='([HOUR_0_11]*30.0+[MINUTE]*0.5+[SECOND_MILLISECOND]/120.0)'
minute='([MINUTE]*6.0+[SECOND_MILLISECOND]/10.0)'
aod_hour='([HOUR_0_11]*30.0+[MINUTE]*0.5)'
aod_minute='([MINUTE]*6.0)'

root=E.Element('WatchFace',width='480',height='480')
el(root,'Metadata',key='CLOCK_TYPE',value='ANALOG')
el(root,'Metadata',key='PREVIEW_TIME',value='13:33:38')
uc=el(root,'UserConfigurations')
pc=el(uc,'ListConfiguration',id='palette',displayName='palette',defaultValue='carbon')
for i,k in enumerate(PALETTES):el(pc,'ListOption',id=k,displayName=k,icon='editor_palette_'+k)
scene=el(root,'Scene',backgroundColor='#000000')
face=active(scene,'ActiveMechanism')
palette(face,lambda p,i:image(p,f'plate_{i}'))
image(face,'ring_chrome')
image(face,'ring_teeth',f'(({phase}%1.0)*6.0)')
def coloured_tooth(p,i):
 g=group(p,f'EnamelTooth_{i}',pivotX=0.5,pivotY=0.5);tf(g,'angle',mark)
 image(g,f'mark_{i}')
palette(face,coloured_tooth)
image(face,'lever_bed')
frames(face,'return_',f'round(clamp({lift},0.0,1.0)*16.0)',17)
image(face,'lever_pin')
image(face,'lever_pawl',f'(-24.0*{lift})',pivot=(202,417))
image(face,'cavity')
cavity=group(face,'BalanceAperture',x=174,y=277,width=132,height=132)
# Native aperture mask, independent of palette and clock state.
mask=el(cavity,'PartDraw',x=0,y=0,width=132,height=132,renderMode='MASK')
e=el(mask,'Ellipse',x=7,y=7,width=118,height=118)
tf(e,'x','7.4');tf(e,'y','7.4');tf(e,'width','117.2');tf(e,'height','117.2')
el(e,'Fill',color='#FFFFFF')
origin=(174,277)
image(cavity,'cog_left',f'(({train}%24.0)*15.0)',pivot=(202,316),origin=origin)
image(cavity,'cog_right',f'(-({train}%27.0)*360.0/27.0)',pivot=(277,370),origin=origin)
image(cavity,'spring_back',origin=origin)
frames(cavity,'spring_',f'round(clamp(({beat}+72.0)/6.0,0.0,24.0))',25,origin=origin)
image(cavity,'rim',origin=origin)
image(cavity,'spokes',beat,pivot=(240,343),origin=origin)
image(face,'bridge')
# One optional, real, user-configurable native slot. Empty is invisible and
# the authored AOD has no provider artwork. Place below moving hands.
slot=el(scene,'ComplicationSlot',slotId=1,displayName='provider',x=186,y=263,width=108,height=22,supportedTypes='SHORT_TEXT MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
el(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
el(slot,'BoundingRoundBox',x=0,y=0,width=108,height=22,cornerRadius=11)
el(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
colors=['#FFEDC9','#EAF8FF','#FFF1CA']
c=el(slot,'Complication',type='SHORT_TEXT')
def reading(p,i):
 pt=el(p,'PartText',x=0,y=0,width=108,height=22)
 t=el(pt,'Text',align='CENTER',maxLines=1);f=el(t,'Font',family='SYNC_TO_DEVICE',size=14,color=colors[i])
 tmpl=el(f,'Template');tmpl.text='%s';el(tmpl,'Parameter',expression='[COMPLICATION.TEXT]')
palette(c,reading)
c=el(slot,'Complication',type='MONOCHROMATIC_IMAGE')
def icon(p,i):
 pt=el(p,'PartImage',x=44,y=1,width=20,height=20,tintColor=colors[i])
 el(pt,'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
palette(c,icon)
el(slot,'Complication',type='EMPTY')
hands=active(scene,'ActiveHands')
def draw_hands(p,i):
 image(p,f'hour_{i}',hour)
 image(p,f'minute_{i}',minute)
 image(p,f'hub_{i}')
palette(hands,draw_hands)
lume=ambient(scene,'Ambient')
def draw_lume(p,i):
 image(p,f'aod_{i}')
 image(p,f'aod_hour_{i}',aod_hour)
 image(p,f'aod_minute_{i}',aod_minute)
 image(p,f'aod_hub_{i}')
palette(lume,draw_lume)
normalize_tree(root);E.indent(root,space='  ')
(ROOT/'res/raw/watchface.xml').write_text(E.tostring(root,encoding='unicode')+'\n')
