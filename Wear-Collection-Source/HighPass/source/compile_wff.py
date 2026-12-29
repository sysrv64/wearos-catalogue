#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile source-derived cropped images, dyadic route intervals, and live geometry to WFF."""
import json,xml.etree.ElementTree as E
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def el(p,tag,**attrs):return E.SubElement(p,tag,{a:str(b) for a,b in attrs.items()})
def tx(p,target,value):return el(p,'Transform',target=target,value=value)
def group(p,name,x=0,y=0,w=480,h=480,alpha=255):return el(p,'Group',name=name,x=x,y=y,width=w,height=h,alpha=alpha)
def mode(p,name,ambient):
 g=group(p,name,alpha=0 if ambient else 255);el(g,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0);return g
def pic(p,n,tint=None):
 x,y,r,b=BOUNDS[n];a=dict(x=x,y=y,width=r-x,height=b-y)
 if tint:a['tintColor']=tint
 q=el(p,'PartImage',**a);el(q,'Image',resource=n);return q
def condition(p,expr,name='select'):
 q=el(p,'Condition');q1=el(q,'Expressions');el(q1,'Expression',name=name).text=expr;return el(q,'Compare',expression=name)
def ref(p,n,expr):
 q=el(p,'PartDraw',name=n,x=0,y=0,width=480,height=480);l=el(q,'Line',startX=0,startY=0,endX=0,endY=0)
 el(l,'Stroke',color='#00000000',thickness=1,cap='BUTT');tx(l,'startX',expr);el(l,'Reference',name=n,source='startX',defaultValue=0)
def f(x):return f'{x:.8f}'.rstrip('0').rstrip('.') if x else '0'
phase='[REFERENCE.hp_phase]';direction='([MINUTE]%2 == 0)';accent='[CONFIGURATION.route_accent.0]';shadow='[CONFIGURATION.route_accent.1]';arrow='[CONFIGURATION.route_accent.2]'
def interpolate(l,r,ph=phase):
 if r-l==1:
  a=SAMPLE[l][1]; b=SAMPLE[r][1];return f'({f(a)}+({f(b-a)})*({ph}*2-{l}))'
 m=(l+r)//2
 return f'({ph}*2 < {m} ? {interpolate(l,m,ph)} : {interpolate(m,r,ph)})'
def interval(p,l,r,pl=None,pr=None):
 left=f'{direction} && {phase}*2 >= {r}'+(f' && {phase}*2 < {pr}' if pr is not None else '')
 right=f'!{direction} && {phase}*2 <= {l}'+(f' && {phase}*2 > {pl}' if pl is not None else '')
 g=group(p,f'route_{l}_{r}')
 tx(g,'alpha',f'(({left}) || ({right})) ? 255 : 0')
 pic(g,f'hp_shadow_{l}_{r}',shadow);pic(g,f'hp_route_{l}_{r}',accent)
 if r-l>1:
  m=(l+r)//2;interval(p,l,m,l,r);interval(p,m,r,l,r)
def ellipse(p,x,y,d,color):
 e=el(p,'Ellipse',x=x,y=y,width=d,height=d);el(e,'Fill',color=color)
def bead(p,i):
 x,y=SAMPLE[i*20];r=5.4 if i==3 else 3.8;r2=3.8 if i==3 else 2.5
 d=el(p,'PartDraw',x=0,y=0,width=480,height=480);ellipse(d,f(x-r),f(y-r),f(r*2),'#131916');ellipse(d,f(x-r2),f(y-r2),f(r2*2),'#f7f7f3')
 # Beads flip only every 10 seconds; drive them from 1 Hz [SECOND], not MILLISECOND.
 g=group(p,f'bead_{i}');tx(g,'alpha',f'(({direction} && [SECOND] >= {i*10}) || (!{direction} && 60-[SECOND] <= {i*10})) ? 255 : 0')
 d=el(g,'PartDraw',x=0,y=0,width=480,height=480);ellipse(d,f(x-r2),f(y-r2),f(r2*2),accent)
def register(p):
 c=el(p,'Condition');e=el(c,'Expressions')
 for i in range(60):el(e,'Expression',name=f's{i}').text=f'[SECOND] == {i}'
 for i in range(60):pic(el(c,'Compare',expression=f's{i}'),f'hp_digit_{i}')
 # The arrow has a static footprint but rotates around its own center (not dial center).
 # Use two explicitly oriented instances with the forward/reverse condition.
 ca=condition(p,direction,'forward');pic(ca,'hp_arrow',arrow)
 cb=condition(p,f'!{direction}','reverse')
 a=group(cb,'reverseArrow',x=0,y=260,w=480,h=220);tx(a,'angle','180')
 x,y,r,b=BOUNDS['hp_arrow'];q=el(a,'PartImage',x=x,y=y-260,width=r-x,height=b-y,tintColor=arrow);el(q,'Image',resource='hp_arrow')
def clockhands(p,label,ambient):
 # Hour/minute hands and 8 shadow layers move ~0.005 px/frame; run at 1 Hz.
 sec='0' if ambient else '[SECOND]'
 for n,a in [('hour',f'[HOUR_0_11]*30+[MINUTE]*.5+({sec})/120'),('minute',f'[MINUTE]*6+({sec})/10')]:
  if not ambient:
   for i in range(4):
    g=group(p,f'{label}{n.title()}Shadow{i}');tx(g,'x',f(1+i*.8));tx(g,'y',f(2+i*1.7));tx(g,'angle',a);pic(g,f'hp_{n}_shadow{i}')
  g=group(p,f'{label}{n.title()}');tx(g,'angle',a);pic(g,f'hp_{n}_'+('ambient' if ambient else 'active'))
 pic(p,'hp_pin_'+('ambient' if ambient else 'active'))
def complication(s):
 q=el(s,'ComplicationSlot',x=177,y=91,width=126,height=30,slotId=101,name='summit_provider',displayName='provider',isCustomizable='TRUE',supportedTypes='SHORT_TEXT MONOCHROMATIC_IMAGE EMPTY')
 el(q,'BoundingRoundBox',x=0,y=0,width=126,height=30,cornerRadius=15)
 el(q,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
 el(q,'Complication',type='EMPTY')
 for type in ('SHORT_TEXT','MONOCHROMATIC_IMAGE'):
  a=el(q,'Complication',type=type)
  g=el(a,'Group',name='Summit'+type,x=0,y=0,width=126,height=30)
  d=el(g,'PartDraw',x=0,y=0,width=126,height=30);r=el(d,'RoundRectangle',x=1,y=1,width=124,height=28,cornerRadiusX=14,cornerRadiusY=14);el(r,'Fill',color='#000000')
  if type=='SHORT_TEXT':
   t=el(g,'PartText',x=4,y=0,width=118,height=30);text=el(t,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE',ellipsis='TRUE');ft=el(text,'Font',family='SYNC_TO_DEVICE',size=15,weight='BOLD',color='#dce5e2');a=el(ft,'Template');a.text='%s';el(a,'Parameter',expression='[COMPLICATION.TEXT]')
  else:
   t=el(g,'PartImage',x=48,y=0,width=30,height=30,tintColor='#DCE5E2');el(t,'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
def compile():
 root=E.Element('WatchFace',width='480',height='480')
 el(root,'Metadata',key='CLOCK_TYPE',value='ANALOG')
 el(root,'Metadata',key='PREVIEW_TIME',value='10:08:47')
 conf=el(root,'UserConfigurations');c=el(conf,'ColorConfiguration',id='route_accent',displayName='route_accent',defaultValue='original')
 for i,col in [
     ('original', '#FF342E #550A0A #FF5449'),
     ('amber', '#F9B544 #65420D #FFD479'),
     ('ice', '#63D7FF #16495B #82DFFF'),
     ('alpine', '#A6DB72 #324815 #D4F1A8'),
     ('orchid', '#CC9DF7 #40235C #E6C6FF'),
     ('glacier', '#F1F5FA #424C56 #FFFFFF'),
     ('coral', '#FF9179 #5A2523 #FFB8A8'),
 ]:el(c,'ColorOption',id=i,displayName=i,colors=col)
 s=el(root,'Scene',backgroundColor='#000000')
 active=mode(s,'activeDial',False);pic(active,'hp_plate')
 # Drive the 239 RidgeProgress route layers at 2 Hz (matches the 0.5s segment grid)
 # while keeping the moving red Marker dot silky-smooth at 60 FPS below.
 ref(active,'hp_phase',f'floor(({direction} ? [SECOND_MILLISECOND] : 60-[SECOND_MILLISECOND])*2)/2')
 route=group(active,'RidgeProgress');interval(route,0,120)
 for i in range(7):bead(active,i)
 prev_c=condition(active,'[SECOND]==0','prev_fade')
 g=group(prev_c,'PreviousTrail');p='clamp([SECOND_MILLISECOND]/.8,0,1)';tx(g,'alpha',f'255*(1-{p}*{p}*(3-2*{p}))');pic(g,'hp_previous',accent)
 register(active)
 ambient=mode(s,'ambientDial',True);pic(ambient,'hp_ambient')
 complication(s)
 ah=mode(s,'activeHands',False)
 ref(ah,'hp_marker_phase',f'{direction} ? [SECOND_MILLISECOND] : 60-[SECOND_MILLISECOND]')
 marker_phase='[REFERENCE.hp_marker_phase]'
 ref(ah,'hp_x',f'{marker_phase} <= 30 ? 74+167*{marker_phase}/30 : 241+165*({marker_phase}-30)/30')
 ref(ah,'hp_y',interpolate(0,120,marker_phase))
 clockhands(ah,'active',False)
 g=group(ah,'Marker',w=22,h=22)
 tx(g,'x','[REFERENCE.hp_x]-11');tx(g,'y','[REFERENCE.hp_y]-11')
 d=el(g,'PartDraw',x=0,y=0,width=22,height=22)
 ellipse(d,1,1,20,'#BA020505');ellipse(d,2.9,2.9,16.2,'#FFFFFF');ellipse(d,5.3,5.3,11.4,accent)
 amh=mode(s,'ambientHands',True);clockhands(amh,'ambient',True)
 E.indent(root);E.ElementTree(root).write(ROOT/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
if __name__=='__main__':
 BOUNDS=json.loads((ROOT/'source/bounds.json').read_text());SAMPLE=json.loads((ROOT/'source/samples.json').read_text());compile()
