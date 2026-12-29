#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile cropped source-derived Ink masks into native WFF. No runtime code."""
import json, math, xml.etree.ElementTree as E
from pathlib import Path
root=Path(__file__).resolve().parents[1]
layout=json.loads((root/'source/layout.json').read_text())
N=120
palette=[
 ('original','Original','#F5F6F8 #B2B4B9 #FF1928 #FFFFFF #DC3033'),
 ('frost','Frost','#F1F7FB #A0ABB3 #48BFE8 #FFFFFF #31A4C9'),
 ('amber','Amber','#FCF6E8 #B7B1A4 #F2A347 #FFFFFF #BA7D37'),
 ('mono','Mono','#F5F6F8 #B2B4B9 #A6A6A6 #FFFFFF #8D8D8D'),
]
palette.extend([
    ('iris', 'Iris', '#F6EEFF #C0B1CF #C5A0FF #FFF9FF #9978D3'),
    ('jade', 'Jade', '#EBFFF6 #9CBEB2 #54DBAD #FFFFFF #329F80'),
    ('rose', 'Rose', '#FFF1F6 #C5ADB8 #FF7AA7 #FFFFFF #CD5880'),
])
def elem(p,t,**kw):return E.SubElement(p,t,{k:str(v) for k,v in kw.items()})
def group(p,name,**kw):return elem(p,'Group',name=name,x=0,y=0,width=480,height=480,**kw)
def color(i):return f'[CONFIGURATION.palette.{i}]'
def transform(p,t,v):return elem(p,'Transform',target=t,value=v)
def ambient(p,a):return elem(p,'Variant',mode='AMBIENT',target='alpha',value=a)
def img(p,name,key,tint=None):
 x,y,w,h=layout[key]
 q=elem(p,'PartImage',name=name,x=x,y=y,width=w,height=h,**({'tintColor':tint} if tint else {}))
 elem(q,'Image',resource=key);return q
def cond(p,pairs):
 q=elem(p,'Condition');es=elem(q,'Expressions')
 for name,expr in pairs:elem(es,'Expression',name=name).text=expr
 return {name:elem(q,'Compare',expression=name) for name,_ in pairs}
def ellipse(p,name,x,y,w,h,ink):
 q=elem(p,'PartDraw',name=name,x=0,y=0,width=480,height=480)
 elem(elem(q,'Ellipse',x=x,y=y,width=w,height=h),'Fill',color=ink)
sec='([SECOND]+[MILLISECOND]/1000)'
phase='([MINUTE]%2)'
w=E.Element('WatchFace',width='480',height='480')
elem(w,'Metadata',key='CLOCK_TYPE',value='ANALOG')
elem(w,'Metadata',key='PREVIEW_TIME',value='10:08:37')
cs=elem(w,'UserConfigurations')
p=elem(cs,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
for pid,label,colors in palette:elem(p,'ColorOption',id=pid,displayName=pid,colors=colors)
ticks=elem(cs,'ListConfiguration',id='minute_scale',displayName='minute_scale',defaultValue='hidden')
for x in ('hidden','visible'):elem(ticks,'ListOption',id=x,displayName=x)
scene=elem(w,'Scene',backgroundColor='#000000')
active=group(scene,'Active');ambient(active,0)
for i in range(4):
 img(active,'Outline'+str(i),f'ink_outline_{i}_active',color(1))
 glyph=group(active,f'Glyph{i}')
 start=i*15;end=(i+1)*15
 full=f'({phase}==0&&[SECOND]>={end})||({phase}==1&&[SECOND]<{start})'
 img(cond(glyph,[('full',full)])['full'],f'Full{i}',f'ink_full_{i}',color(0))
# Invert dispatch: only 7 [MILLISECOND] checks across the whole watch face
# (picking sub-second slot 0..7), then pure 1 Hz [SECOND] binary trees inside.
def emit_frame_leaf(parent,s,sub):
 i=s//15;k=(s%15)*8+sub
 g=group(parent,f'Frame{i}_{k}')
 write=f'ink_write_{i}_{k}';erase=f'ink_full_{i}' if k==0 else f'ink_erase_{i}_{k}'
 pairs=[]
 if write in layout:pairs.append(('write',f'{phase}==0'))
 if erase in layout:pairs.append(('erase',f'{phase}==1'))
 if pairs:
  b=cond(g,pairs)
  for name,_ in pairs:img(b[name],f'{name}_{i}_{k}',write if name=='write' else erase,color(0))
 img(g,f'Nib{i}_{k}',f'ink_nib_{i}_{k}',color(2))
def sec_tree(parent,lo,hi,sub):
 if hi-lo==1:
  emit_frame_leaf(parent,lo,sub);return
 mid=(lo+hi)//2
 q=elem(parent,'Condition');es=elem(q,'Expressions')
 elem(es,'Expression',name='first').text=f'[SECOND]<{mid}'
 sec_tree(elem(q,'Compare',expression='first'),lo,mid,sub)
 sec_tree(elem(q,'Default'),mid,hi,sub)
def ms_tree(parent,lo,hi):
 if hi-lo==1:
  sec_tree(parent,0,60,lo);return
 mid=(lo+hi)//2
 q=elem(parent,'Condition');es=elem(q,'Expressions')
 elem(es,'Expression',name='first').text=f'[MILLISECOND]<{mid*125}'
 ms_tree(elem(q,'Compare',expression='first'),lo,mid)
 ms_tree(elem(q,'Default'),mid,hi)
ms_tree(group(active,'ActiveFrames'),0,8)

t=group(cond(active,[('visible','[CONFIGURATION.minute_scale]=="visible"')])['visible'],'MinuteScale')
img(t,'MinorTicks','ink_ticks_minor','#929699');img(t,'MajorTicks','ink_ticks_major',color(3))
aod=group(scene,'Ambient',alpha=0);ambient(aod,255)
for i in range(4):img(aod,'AodOutline'+str(i),f'ink_outline_{i}_ambient','#63676E')
# The four diagonals are clear of every authored numeral, ink frame and
# moving nib. Real hands retain occlusion priority; providers do not render in AOD.
def provider_slot(slot_id, label, x, y):
    slot=elem(scene,'ComplicationSlot',slotId=slot_id,displayName=label,
              x=x,y=y,width=62,height=22,
              supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',
              isCustomizable='TRUE')
    elem(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
    elem(slot,'BoundingRoundBox',x=0,y=0,width=62,height=22,cornerRadius=11)
    ambient(slot,0)
    for typ,expression in [
        ('SHORT_TEXT','[COMPLICATION.TEXT]'),
        ('RANGED_VALUE','textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')
    ]:
        comp=elem(slot,'Complication',type=typ)
        text=elem(elem(comp,'PartText',x=0,y=0,width=62,height=22),'Text',
                  align='CENTER',maxLines=1,ellipsis='TRUE')
        font=elem(text,'Font',family='SYNC_TO_DEVICE',size=12,color=color(0))
        template=elem(font,'Template')
        template.text='%s'
        elem(template,'Parameter',expression=expression)
    comp=elem(slot,'Complication',type='MONOCHROMATIC_IMAGE')
    elem(elem(comp,'PartImage',x=20,y=0,width=22,height=22,tintColor=color(0)),
         'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
    elem(slot,'Complication',type='EMPTY')
provider_slot(1,'provider',310,116)
provider_slot(2,'provider_top_left',108,116)
provider_slot(3,'provider_bottom_left',108,342)
provider_slot(4,'provider_bottom_right',310,342)
# Rotation around the dial centre; exact native expressions independently
# handle active versus minute-quantised ambient. Minute then hour draw order.
for mode in ('Live','Aod'):
 is_aod=mode=='Aod'
 g=group(scene,mode+'Hands',alpha=0 if is_aod else 255);ambient(g,255 if is_aod else 0)
 minute='[MINUTE]' if is_aod else '([MINUTE]+[SECOND]/60)'
 for hand,angle,ink in [('min',f'{minute}*6','#D6DADE' if is_aod else color(3)),('hour',f'(([HOUR_0_23]%12)+{minute}/60)*30',color(4 if is_aod else 2))]:
  o=group(g,mode+'_'+hand,pivotX=.5,pivotY=.5);transform(o,'angle',angle)
  img(o,'Halo',f'ink_hand_{hand}_halo')
  img(o,'Fill',f'ink_hand_{hand}_fill',ink)
 ellipse(g,'Hub',230,230,20,20, '#FFFFFF')
 ellipse(g,'HubCutout',235,235,10,10,'#000000')
E.indent(w);E.ElementTree(w).write(root/'res/raw/watchface.xml',encoding='utf-8')

contract=E.Element('WffContract',version='1')
# Every 15-second boundary and frame selection across both directions; all
# four hands sampled at actual clock instants. AOD must hide all animated ink.
for m in (8,9,59,0):
 for s in (0,.125,7.5,14.875,15,15.125,22.5,29.875,30,30.125,37,44.875,45,45.125,52.5,59.875):
  secint=int(s);milliseconds=round((s-secint)*1000)
  t=f'10:{m:02}:{secint:02}.{milliseconds:03}'
  q=elem(contract,'Scenario',id=f'active-{m}-{s}',mode='ACTIVE',time=t,date='2026-12-29',zone='UTC')
  elem(q,'Visible',id='live',select="//Group[@name='Active']",count=1)
  elem(q,'Visible',id='aod',select="//Group[@name='Ambient']",count=0)
  elem(q,'Visible',id='livehands',select="//Group[@name='LiveHands']",count=1)
  elem(q,'Visible',id='aodhands',select="//Group[@name='AodHands']",count=0)
  i=int(s/15);k=int((s-i*15)*8)
  elem(q,'Visible',id='selected-frame',select=f"//Group[@name='Frame{i}_{k}']",count=1)
  elem(q,'Visible',id='one-frame',select="//Group[starts-with(@name,'Frame')]",count=1)
  elem(q,'Visible',id='one-nib',select="//PartImage[starts-with(@name,'Nib')]",count=1)
  elem(q,'Visible',id='full-glyph-count',select="//PartImage[starts-with(@name,'Full')]",count=(i if m%2==0 else 3-i))
for m in (0,8,9,59):
 q=elem(contract,'Scenario',id=f'ambient-{m}',mode='AMBIENT',time=f'10:{m:02}:37',date='2026-12-29',zone='UTC')
 for label,n,count in [('live','Active',0),('aod','Ambient',1),('livehands','LiveHands',0),('aodhands','AodHands',1)]:
  elem(q,'Visible',id=label,select=f"//Group[@name='{n}']",count=count)
 elem(q,'Visible',id='no-nib',select="//PartImage[starts-with(@name,'Nib')]",count=0)
 elem(q,'Visible',id='ambient-outlines',select="//PartImage[starts-with(@name,'AodOutline')]",count=4)
E.indent(contract);E.ElementTree(contract).write(root/'source/verity-contract.xml',encoding='utf-8')
