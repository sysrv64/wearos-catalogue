#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Perch native WFF authoring. All motion is native; no reference-DAG or
image-sequence animation. Minute plans are computed directly from the supplied
concept. Disjoint native conditional trees keep per-frame expressions small.
"""
from pathlib import Path
from collections import defaultdict
import argparse, json, math, hashlib, os, re, tempfile, subprocess, shutil
from xml.etree import ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
M=json.loads(subprocess.check_output(['node',str(ROOT/'source/model.cjs')],text=True))
PLANS=M['plans']; PALETTES=M['palettes']; NAMES=['sage','mist','maple']
def fmt(x):
 if isinstance(x,float):return f'{x:.12f}'.rstrip('0').rstrip('.') or '0'
 return str(x)
def N(p,tag,**attrs):return E.SubElement(p,tag,{k:fmt(v) for k,v in attrs.items()})
def tr(p,target,value):N(p,'Transform',target=target,value=value)
def dyn(q,field,value):
 if isinstance(value,str):tr(q,field,value)
 elif value!=int(value):tr(q,field,fmt(value))
 else:q.set(field,str(int(value)))
def group(p,name,x=0,y=0,w=480,h=480,**a):return N(p,'Group',name=name,x=x,y=y,width=w,height=h,**a)
def mode(p,name,aod):
 g=group(p,name,alpha=0 if aod else 255)
 N(g,'Variant',mode='AMBIENT',target='alpha',value=255 if aod else 0)
 return g
def color(p,key,value):
 if not isinstance(value,int):p.set(key,value);return
 vals=[c[value].upper() for c in PALETTES]
 p.set(key,vals[0])
 def rgb(hexcolor):return 'colorRgb('+','.join(str(int(hexcolor[i:i+2],16)) for i in (1,3,5))+')'
 tr(p,key,f'[CONFIGURATION.palette] == "mist" ? {rgb(vals[1])} : [CONFIGURATION.palette] == "maple" ? {rgb(vals[2])} : {rgb(vals[0])}')
def draw(p,w=480,h=480):return N(p,'PartDraw',x=0,y=0,width=w,height=h)
def line(p,a,b,col,w):
 g=draw(p);q=N(g,'Line',startX=0,startY=0,endX=1,endY=1)
 color(N(q,'Stroke',thickness=w,cap='ROUND'),'color',col)
 for k,v in zip(('startX','startY','endX','endY'),(*a,*b)):dyn(q,k,v)
 return q
def circle(p,x,y,r,col):
 q=N(draw(p),'Ellipse',x=int(x-r),y=int(y-r),width=int(2*r),height=int(2*r))
 color(N(q,'Fill'),'color',col)
 for k,v in [('x',x-r),('y',y-r),('width',2*r),('height',2*r)]:dyn(q,k,v)
 return q
def tint(i):return i

# Geometry/resource crop coordinates are source SVG units. All raster masks
# come from original vector paths, preserving the source shape and typography.
AS={}
for s in ['12','3','6','9']: AS['numeral_'+s]=(0,0,60,42,M['digits'][s])
def fragxml(s):return E.fromstring('<g>'+s+'</g>')
def whiten(e):
 for part in e.iter():
  for k in ['fill','stroke']:
   if k in part.attrib and part.get(k)!='none':part.set(k,'#ffffff')
 return E.tostring(e,encoding='unicode')
for source,key in [('leafActive','leaf'),('leafAod','ghost')]:
 scene=fragxml(M[source]);leaf=list(scene)[12]
 assert leaf.tag=='g' and leaf.get('transform')=='rotate(0 240 240)' and len(leaf)==3
 # Child 0 is the native stem, children 1 and 2 are the leaf's two paths.
 for n,index in [('main',1),('detail',2)]:
  AS[key+'_'+n]=(190,100,100,136,whiten(leaf[index]))
bird=fragxml(M['birdOpen']); blink=fragxml(M['birdBlink'])
assert len(bird)==2 and len(bird[1])==5 and len(blink[1])==5
parts={
 'legs':(-12,-17,24,20,bird[0]),
 'tail':(-48,-40,64,32,bird[1][0][0]), # pivot -16,-24
 'body':(-32,-56,64,52,bird[1][1]),
 'bill':(20,-42,18,16,bird[1][2]),
 'eye':(10,-42,12,12,bird[1][3]),
 'blink':(10,-42,12,12,blink[1][3]),
 'wing':(-37,-44,80,40,bird[1][4][0]), # pivot 3,-24
}
for name,(x,y,w,h,e) in parts.items():AS['bird_'+name]=(x,y,w,h,whiten(e))
def raster(svg,dst,tmp):
 src=tmp/(dst.stem+'.svg');src.write_text(svg)
 subprocess.run(['inkscape',str(src),f'--export-filename={dst}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def assetgen(out):
 from PIL import Image
 out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='perch-vectors-') as t:
  tmp=Path(t)
  for name,(x,y,w,h,s) in AS.items():
   svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{2*w}" height="{2*h}" viewBox="{x} {y} {w} {h}">{s}</svg>'
   dst=out/(name+'.png');raster(svg,dst,tmp)
   with Image.open(dst) as im:
    alpha=im.convert('RGBA').getchannel('A');img=Image.new('RGBA',im.size,(255,255,255,0));img.putalpha(alpha);img.save(dst,optimize=True)
  raster(M['preview'],out/'preview.png',tmp)

def img(p,name,x,y,w,h,col,angle=None,pvx=0,pvy=0,alpha=None):
 q=N(p,'PartImage',x=x,y=y,width=w,height=h,pivotX=pvx,pivotY=pvy)
 color(q,'tintColor',col)
 N(q,'Image',resource=name)
 if angle is not None:tr(q,'angle',angle)
 if alpha is not None:tr(q,'alpha',alpha)
 return q
def static_asset(p,name,x,y,col,offset=(0,0),**kwargs):
 ax,ay,w,h,_=AS[name]
 return img(p,name,x+ax+offset[0],y+ay+offset[1],w,h,col,**kwargs)

SEC='[SECOND_MILLISECOND]'
MID='([HOUR_0_11]*60+[MINUTE])'
# Hands move ~0.005 px/frame; run them at 1 Hz instead of 60 Hz.
MA='([MINUTE]*6+[SECOND]/10.0)'
OLDMIN='(([MINUTE]+59)%60)'
OMA=f'({OLDMIN}*6+5.999999)'
HA='([HOUR_0_11]*30+[MINUTE]*0.5+[SECOND]/120.0)'
PH=f'({SEC}%10.0)'
def add(a,b):return f'({a})+({b})'
def sub(a,b):return f'({a})-({b})'
def mul(a,b):return f'({a})*({b})'
def smooth(q):return f'(({q})*({q})*(3-2*({q})))'
def qclip(v):return f'clamp({v},0,1)'
def ramp(q,a,b):return smooth(qclip(f'(({q})-{fmt(a)})/{fmt(b-a)}'))
FL_Q=qclip(f'{SEC}/1.24'); FL_U=smooth(FL_Q); FL_ARC=f'(4*{FL_Q}*(1-{FL_Q}))'
HOP_Q=qclip(f'{PH}/0.49');HOP_U=smooth(HOP_Q)
HOP_ARC=f'({SEC}<10 ? 0 : 4*{HOP_Q}*(1-{HOP_Q}))'
HOP_P=f'({SEC}<10 ? 0 : (floor({SEC}/10.0)-1+{HOP_U})/5.0)'
def sin(a):return f'sin(rad({a}))'
def cos(a):return f'cos(rad({a}))'
def planid(p):return (p.get('side'),p.get('root',0),p.get('first',0),p.get('run',0),p.get('tilt',0))
GROUPS=[]; PLANID=[]
for p in PLANS:
 k=planid(p)
 if k not in GROUPS:GROUPS.append(k)
 PLANID.append(GROUPS.index(k))
def ranges(ids):
 ordered=sorted(ids);out=[]
 for i in ordered:
  if out and i==out[-1][1]+1:out[-1][1]=i
  else:out.append([i,i])
 return out
def select_expr(ids):
 return '('+' || '.join(f'{MID}=={a}' if a==b else f'({MID}>={a} && {MID}<={b})' for a,b in ranges(ids))+')'
def conditions(p,prefix,table):
 # Every branch owns exactly one Group, per WFF Compare contract.
 c=N(p,'Condition'); ex=N(c,'Expressions')
 result=[]
 for i,(key,expr) in enumerate(table):
  name=f'{prefix}_{i}';N(ex,'Expression',name=name).text=expr
  result.append((key,N(c,'Compare',expression=name)))
 return result
def groups_by(keyfn,exclude=lambda k:False):
 d=defaultdict(list)
 for i,cur in enumerate(PLANID):
  k=keyfn(cur,PLANID[(i+719)%720])
  if not exclude(k):d[k].append(i)
 return [(k,select_expr(v)) for k,v in d.items()]
def pose(k,angle,minute,progress):
 side,root,first,run,tilt=GROUPS[k]
 if side==0:
  r=f'(71+51*({progress}))'
  x=mul(r,sin(angle));y=mul('-'+r,cos(angle))
  a=f'({angle}-({minute}<30 ? 90 : 270))'
  f=f'({minute}<30 ? 1 : -1)'
  return x,y,a,f,None
 theta=side*tilt
 ax=side*math.cos(math.radians(theta));ay=side*math.sin(math.radians(theta))
 x0=mul(fmt(root),sin(angle));y0=mul(fmt(-root),cos(angle))
 d=f'({first}+{run}*({progress}))'
 x=add(x0,mul(fmt(ax),d));y=add(y0,mul(fmt(ay),d))
 end=(x0,y0,ax,ay,first+run+11)
 return x,y,fmt(theta),fmt(side),end

def phase_group(parent, name, predicate):
 # Separate the rapidly changing phase from minute-only dispatch. This
 # keeps all excluded geometry dormant and the inner clock plan independent
 # of millisecond-source updates. Branch coordinates and draw order stay put.
 c=N(parent,'Condition');ex=N(c,'Expressions')
 N(ex,'Expression',name='phase').text=predicate
 return group(N(c,'Compare',expression='phase'),name+'Phase')

def twig_group(parent,prefix,old):
 # Only true, positive-length twigs are rendered (no round-cap dot).
 grow=f'(1-{ramp(FL_Q,.09,.45)})' if old else f'({SEC}<1.24 ? {ramp(FL_Q,.48,.88)} : 1)'
 timeguard=f'({grow})>0'
 table=groups_by((lambda cur,old:old) if old else (lambda cur,old:cur),lambda k:GROUPS[k][0]==0)
 for k,branch in conditions(phase_group(parent,prefix,timeguard),prefix,table):
  g=group(branch,f'{prefix}Plan{k}')
  a=OMA if old else MA;mi=OLDMIN if old else '[MINUTE]'
  pose_end=pose(k,a,mi,'0')[4];sx,sy,ax,ay,length=pose_end
  x0=add('240',sx);y0=add('240',sy)
  line(g,(x0,y0),(add(x0,mul(fmt(ax*length),grow)),add(y0,mul(fmt(ay*length),grow))),tint(5),3.9)
def bird_parts(p,x,y,angle,face,width,arc,wing,nodphase):
 # Explicit nested pivots: translate/rotate, then mirror, then local nod.
 # Original bird is authored around foot=(0,0), our local foot=(64,80).
 pos=group(p,'BirdPose',w=128,h=128,pivotX=.5,pivotY=.625)
 tr(pos,'x',add('176',x));tr(pos,'y',add('160',y));tr(pos,'angle',angle)
 flip=group(pos,'BirdMirror',w=128,h=128,pivotX=.5,pivotY=.625)
 tr(flip,'scaleX',mul(face,width))
 static_asset(flip,'bird_legs',64,80,tint(4),alpha=f'255*(1-({arc}))')
 nod=group(flip,'BirdNod',w=128,h=128,pivotX=.5,pivotY=71/128)
 nose=f'clamp(-({angle})*({face})*0.51,-14,18)'
 if nodphase:nose=f'{nose}+4*({ramp(PH,2,2.25)}-{ramp(PH,2.6,2.92)})'
 tr(nod,'angle',nose)
 static_asset(nod,'bird_tail',64,80,tint(4),angle=mul('5',arc),pvx=.5,pvy=.5)
 static_asset(nod,'bird_body',64,80,tint(3))
 static_asset(nod,'bird_bill',64,80,tint(0))
 blink=f'abs({PH}-4.14)<0.085'
 static_asset(nod,'bird_eye',64,80,'#142015',alpha=f'({blink}) ? 0 : 255' if nodphase else '255')
 if nodphase:static_asset(nod,'bird_blink',64,80,'#192219',alpha=f'({blink}) ? 255 : 0')
 static_asset(nod,'bird_wing',64,80,tint(4),angle=wing,pvx=.5,pvy=.5)

def birds(parent):
 regular=groups_by(lambda cur,old:cur)
 for k,branch in conditions(phase_group(parent,'Rest',f'{SEC}>=1.24'),'Rest',regular):
  g=group(branch,f'RestPlan{k}')
  x,y,angle,face,_=pose(k,MA,'[MINUTE]',HOP_P)
  wing=f'({HOP_ARC})*(16+12*sin(rad(360*{HOP_Q})))'
  bird_parts(g,x,sub(y,mul('11',HOP_ARC)),angle,face,'1',HOP_ARC,wing,True)
 flight=groups_by(lambda cur,old:(old,cur))
 for (oldk,newk),branch in conditions(phase_group(parent,'Flight',f'{SEC}<1.24'),'Flight',flight):
  g=group(branch,f'FlightPlan{oldk}To{newk}')
  ox,oy,oa,of,_=pose(oldk,OMA,OLDMIN,'1')
  nx,ny,na,nf,_=pose(newk,MA,'[MINUTE]','0')
  u=FL_U;arc=FL_ARC; q=FL_Q
  shrink=f'(1-0.24*{arc})'
  x=mul(add(mul(ox,f'1-{u}'),mul(nx,u)),shrink)
  y=mul(add(mul(oy,f'1-{u}'),mul(ny,u)),shrink)
  distance=f'sqrt(pow(({ox})-({nx}),2)+pow(({oy})-({ny}),2))'
  height=f'(22+clamp(0.2*{distance},0,35))'
  y=sub(y,mul(height,arc))
  angle=mul(add(mul(oa,f'1-{u}'),mul(na,u)),f'1-{arc}')
  # A flight between two fixed same-facing poses never mirrors or shrinks.
  # Keep transitions involving a time-dependent facing as authored.
  if of==nf and of in ('1','-1'):
   face=of; width='1'
  else:
   face=f'({q}<0.5 ? ({of}) : ({nf}))'
   width=f'(({of})!=({nf}) ? 0.66+0.34*abs(2*{q}-1) : 1)'
  wing=f'{arc}*(31+60*sin(rad(1440*{q})))'
  bird_parts(g,x,y,angle,face,width,arc,wing,False)

def dial(scene,aod):
 p=mode(scene,'Ambient' if aod else 'Interactive',aod)
 ink='#A6A99D' if aod else tint(0)
 green='#A6BA9C' if aod else tint(1)
 for i in range(12):
  x=240+204*math.sin(math.radians(i*30));y=240-204*math.cos(math.radians(i*30))
  if i%3==0:img(p,'numeral_'+str(i or 12),round(x-30),round(y-21),60,42,ink)
  else:circle(p,x,y,2.8 if aod else 4.8,'#7F9181' if aod else tint(1))
 hour=group(p,'HourLeaf',pivotX=.5,pivotY=.5)
 tr(hour,'angle','([HOUR_0_11]*30+[MINUTE]*0.5)' if aod else HA)
 line(hour,(240,240),(240,220),green,3.6 if aod else 7)
 static_asset(hour,'ghost_main' if aod else 'leaf_main',0,0,green)
 static_asset(hour,'ghost_detail' if aod else 'leaf_detail',0,0,tint(6) if aod else tint(2))
 # Minute hand in two layers, with original twig ordering between.
 def minute(name,color,thickness):
  g=group(p,name,pivotX=.5,pivotY=.5);tr(g,'angle','[MINUTE]*6' if aod else MA)
  line(g,(240,240),(240,67),color,thickness)
 minute('MinuteShadow','#000000',9 if aod else 12)
 if not aod:
  twig_group(p,'OldTwig',True);twig_group(p,'CurrentTwig',False)
 minute('MinuteStem','#CFD2C6' if aod else tint(0),4.2 if aod else 6.4)
 circle(p,240,240,11,'#000000');circle(p,240,240,5.5 if aod else 7.5,green)
 if not aod:birds(p)
def optional_slot(scene):
 p=N(scene,'ComplicationSlot',slotId='1',displayName='provider',x=266,y=30,width=58,height=22,
     supportedTypes='SHORT_TEXT MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
 N(p,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
 N(p,'BoundingRoundBox',x=0,y=0,width=58,height=22,cornerRadius=11)
 N(p,'Variant',mode='AMBIENT',target='alpha',value=0)
 c=N(p,'Complication',type='SHORT_TEXT');pt=N(c,'PartText',x=0,y=0,width=58,height=22)
 text=N(pt,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
 font=N(text,'Font',family='SYNC_TO_DEVICE',size=13);color(font,'color',tint(0));temp=N(font,'Template');temp.text='%s';N(temp,'Parameter',expression='[COMPLICATION.TEXT]')
 c=N(p,'Complication',type='MONOCHROMATIC_IMAGE');img(c,'[COMPLICATION.MONOCHROMATIC_IMAGE]',20,2,18,18,tint(0))
 N(p,'Complication',type='EMPTY')

def write_xml(out):
 r=E.Element('WatchFace',width='480',height='480');N(r,'Metadata',key='CLOCK_TYPE',value='ANALOG');N(r,'Metadata',key='PREVIEW_TIME',value='06:54:30')
 p=N(N(r,'UserConfigurations'),'ListConfiguration',id='palette',displayName='palette',defaultValue='sage')
 for name in NAMES:N(p,'ListOption',id=name,displayName=name)
 scene=N(r,'Scene',backgroundColor='#000000');dial(scene,False);dial(scene,True);optional_slot(scene)
 E.indent(r,space='  ');out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(E.tostring(r,encoding='utf-8')+b'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--assets',type=Path);p.add_argument('--xml',type=Path);a=p.parse_args()
 if not a.assets and not a.xml:p.error('Specify --assets and/or --xml')
 if a.assets:assetgen(a.assets)
 if a.xml:write_xml(a.xml)
if __name__=='__main__':main()
