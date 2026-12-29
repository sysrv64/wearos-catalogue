#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile source simulation into compact, native WFF piecewise motion. No runtime code."""
import argparse, json, math, struct, xml.etree.ElementTree as E
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(); parser.add_argument('motion',type=Path); parser.add_argument('--output',type=Path,default=root/'res/raw/watchface.xml');parser.add_argument('--contract',type=Path,default=root/'source/verity-contract.xml');args=parser.parse_args()
raw_motion=struct.unpack(f'<{2880*60*2}h',args.motion.read_bytes())
motion=[[(raw_motion[(f*60+j)*2]/64.0,raw_motion[(f*60+j)*2+1]/64.0) for j in range(60)] for f in range(2880)]
motion.append(motion[-1])
def fmt(x,p=4):
 s=f'{float(x):.{p}f}'.rstrip('0').rstrip('.')
 return '0' if s in ('','-0') else s
def elem(p,tag,**kw):return E.SubElement(p,tag,{k:str(v) for k,v in kw.items()})
def group(p,name,x=0,y=0,w=480,h=480,**kw):return elem(p,'Group',name=name,x=x,y=y,width=w,height=h,**kw)
def xf(p,t,v):return elem(p,'Transform',target=t,value=v)
def variant(p,a):elem(p,'Variant',mode='AMBIENT',target='alpha',value=a)
def ref(p,n,v):
 l=elem(elem(p,'PartDraw',x=0,y=0,width=1,height=1),'Line',startX=0,startY=0,endX=0,endY=0)
 elem(l,'Stroke',color='#00000000',thickness=1,cap='BUTT');xf(l,'startX',v);elem(l,'Reference',name=n,source='startX',defaultValue=0)
def r(n): return f'[REFERENCE.{n}]'
def split(tree,start,end): # balanced lookup with no unsafe giant nested chains
 if end-start==1:return tree[start][1]
 m=(start+end)//2
 return f'({tree[m][0]}?{split(tree,start,m)}:{split(tree,m,end)})'
def table(v,key,start=0,prec=4):
 return split([(f'{key}<{i+start}',fmt(x,prec)) for i,x in enumerate(v)],0,len(v))
def compress(seq,tol_transit=.75,tol_rest=2.6):
 # Keep tight fidelity during gate transit (|y|<55) and minute reversal;
 # allow looser tolerance only for resting beads inside the settled piles.
 keep={0,len(seq)-1};stack=[(0,len(seq)-1)]
 while stack:
  a,b=stack.pop()
  if b-a<=1:continue
  x0,y0=seq[a];x1,y1=seq[b];dx,dy=x1-x0,y1-y0;inv=1.0/(b-a)
  best_ratio=-1.0;best_i=-1
  for i in range(a+1,b):
   f=(i-a)*inv
   px,py=seq[i]
   err=math.hypot(px-(x0+f*dx),py-(y0+f*dy))
   t=i/48.0
   tol=tol_transit if (abs(py)<55 or t<0.8 or t>59.2) else tol_rest
   ratio=err/tol
   if ratio>best_ratio:best_ratio=ratio;best_i=i
  if best_ratio>1.0:
   keep.add(best_i);stack.extend(((a,best_i),(best_i,b)))
 return sorted(keep)
def path_expr(vals,idx,key):
 # Pre-expand v0 + (t - t0)*slope into compact b + m*t (saves ~40% XML size).
 out=[]
 for a,b in zip(idx,idx[1:]):
  t0=a/48.0;slope=(vals[b]-vals[a])*48.0/(b-a)
  if abs(slope)<0.005:
   expr=fmt(vals[a],1)
  else:
   intercept=vals[a]-slope*t0
   m_str=fmt(abs(slope),3);b_str=fmt(intercept,2)
   if m_str=='0':expr=fmt(vals[a],1)
   else:expr=f'{b_str}{"+" if slope>=0 else "-"}{m_str}*{key}'
  out.append((f'{key}<{fmt(t0,2)}',expr))
 return split(out,0,len(out))
W=E.Element('WatchFace',width='480',height='480')
elem(W,'Metadata',key='CLOCK_TYPE',value='DIGITAL'); elem(W,'Metadata',key='PREVIEW_TIME',value='10:24:27')
palettes=[('original','#F4F4EE #FF4919 #696969 #A94125 #86878A'),('cyan','#F0F4FF #48BDDB #6E7483 #32778C #8997A9'),('lime','#F2F4E8 #C4D75B #6D756B #79893D #90947E'),('mono','#F4F4EE #B8B8B5 #696969 #777777 #86878A')]
palettes.extend([
    ('orchid', '#F7EEFB #D7A0FF #77717F #8A599E #9C8FA6'),
    ('mango', '#FFF4DD #FFBD62 #777063 #A87B36 #9D9281'),
    ('jade', '#E8F9F1 #56D6B2 #65776F #2B8B72 #849C92'),
])
cfg=elem(elem(W,'UserConfigurations'),'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
for name,colors in palettes:elem(cfg,'ColorOption',id=name,displayName=name,colors=colors)
def color(i):return {5:"#646568",6:"#C7C7C7",7:"#BCBDBD"}[i] if i>4 else f'[CONFIGURATION.palette.{i}]'
scene=elem(W,'Scene',backgroundColor='#000000')
def mask(p,name,x,y,w,h,tint):
 q=elem(p,'PartImage',x=round(x),y=round(y),width=w,height=h,tintColor=tint);elem(q,'Image',resource=name);return q
def select(p,key,start,end,pattern,x,y,w,h,tint):
 c=elem(p,'Condition');ex=elem(c,'Expressions')
 for i in range(start,end+1):elem(ex,'Expression',name=f'v{i}').text=f'({key})=={i}'
 for i in range(start,end+1):mask(elem(c,'Compare',expression=f'v{i}'),pattern.format(i),x,y,w,h,tint)
def digits(p,a):
 for side,origin,ink in [('left',121,color(2) if a else color(0)),('right',359,color(3) if a else color(1))]:
  mask(p,f'hopper_jaw_{side}_{a}',0 if side=='left' else 240,115,240,250,ink)
 for n,origin,key,k,ink in [('HourDigits',121,'[HOUR_0_23]',2,color(0) if a else '#000000'),('MinuteDigits',359,'[MINUTE]',5,color(1) if a else '#000000')]:
  g=group(p,n)
  select(g,f'floor({key}/10)',0,k,f'hopper_num_{a}_{{}}',origin-149*49/188-40,195,80,90,ink)
  select(g,f'{key}%10',0,9,f'hopper_num_{a}_{{}}',origin+149*49/188-40,195,80,90,ink)
letters=json.loads((root/'source/concept/letters.json').read_text())['dot'];scale=19/letters['H'][1][3]
week=['SUN','MON','TUE','WED','THU','FRI','SAT']
def stringwidth(s):return (sum(letters[c][2]+42 for c in s)-42-letters[s[0]][1][0]-letters[s[-1]][2]+letters[s[-1]][1][2])*scale
def calendar(p,a):
 g=group(p,'Calendar',110,20,260,36)
 if not a:
  xf(g,'y','20+([MINUTE]%2)*404')
  # exact source smoothstep around opening/reversal
  t=r('t');u=f'clamp(({t}-0.29)/0.22,0,1)';v=f'clamp(({t}-59.72)/0.28,0,1)'
  xf(g,'alpha',f'255*{u}*{u}*(3-2*{u})*(1-{v}*{v}*(3-2*{v}))')
 # complete text center: half of opposite width and inter-word gap
 dw=table([stringwidth(s) for s in week],'[DAY_OF_WEEK]',1)
 dd=table([stringwidth(f'{d:02}') for d in range(1,32)],'[DAY]',1)
 gapw=table([(letters[s[-1]][2]-letters[s[-1]][1][2])*scale for s in week],'[DAY_OF_WEEK]',1)
 gapd=table([letters[f'{d:02}'[0]][1][0]*scale for d in range(1,32)],'[DAY]',1)
 gap=f'({gapw}+{gapd}+{fmt((letters[" "][2]+84)*scale)})'
 g1=group(g,'Weekday',80,5,100,26);xf(g1,'x',f'80-({dd}+{gap})/2');select(g1,'[DAY_OF_WEEK]',1,7,'hopper_day_{}',0,0,100,26,color(7 if a else 0))
 g2=group(g,'Date',80,5,100,26);xf(g2,'x',f'80+({dw}+{gap})/2');select(g2,'[DAY]',1,31,'hopper_date_{}',0,0,100,26,color(7 if a else 0))
active=group(scene,'Active');variant(active,0)
ref(active,'t','floor(([SECOND]+[MILLISECOND]/1000)*15)/15')
digits(active,0)
beads=group(active,'ActiveBeads')
indices=[]
t_ref=r('t')
for j in range(60):
 seq=[(motion[f][j][0],motion[f][j][1]) for f in range(len(motion))]
 idx=compress(seq); indices.append(idx)
 for k in range(len(idx)-1):
  a,b=idx[k],idx[k+1]
  for i in range(a,b+1):
   f=(i-a)/(b-a)
   ex=seq[i][0]-(seq[a][0]+f*(seq[b][0]-seq[a][0]))
   ey=seq[i][1]-(seq[a][1]+f*(seq[b][1]-seq[a][1]))
   t_i=i/48.0
   tol=.750001 if (abs(seq[i][1])<55 or t_i<0.8 or t_i>59.2) else 2.600001
   assert math.hypot(ex,ey)<=tol, f'Adaptive path exceeded error bound ({math.hypot(ex,ey)} > {tol})'
 # Compute exact monotonic state transitions (supply -> transit -> arrived) to avoid
 # re-evaluating the piecewise y-tree 3 extra times per ball per tick.
 ys=[p[1] for p in seq]
 states=[0 if y<-46 else (1 if y<50 else 2) for y in ys]
 trans=[(f/48.0,states[f]) for f in range(1,len(states)) if states[f]!=states[f-1]]
 assert len(trans)==2 and [s for _,s in trans]==[1,2], f'Ball {j} non-monotonic: {trans}'
 t_enter=fmt(trans[0][0],3);t_arrive=fmt(trans[1][0],3)
 x_expr=path_expr([p[0] for p in seq],idx,t_ref)
 y_expr=path_expr(ys,idx,t_ref)
 # Hoist x/y transforms directly onto the 20x20 ActiveBall_j group (no hop_x/hop_y refs).
 g=group(beads,f'ActiveBall_{j}',230,230,20,20)
 xf(g,'x',f'230.4+({x_expr})');xf(g,'y',f'230.4+({y_expr})*(1-2*([MINUTE]%2))')
 q=elem(g,'Condition');es=elem(q,'Expressions')
 for name,expr,ink in [('supply',f'{t_ref}<{t_enter}',4),('transit',f'{t_ref}>={t_enter}&&{t_ref}<{t_arrive}',1),('arrived',f'{t_ref}>={t_arrive}',0)]:
  elem(es,'Expression',name=name).text=expr
  z=elem(elem(q,'Compare',expression=name),'PartDraw',x=0,y=0,width=20,height=20)
  e=elem(z,'Ellipse',x=0.4,y=0.4,width=19.2,height=19.2);elem(e,'Fill',color=color(ink))
calendar(active,0)
ambient=group(scene,'Ambient',alpha=0);variant(ambient,255);digits(ambient,1)
aodmath=group(ambient,'AmbientMath')
aod=group(ambient,'AmbientBeads')
amotion=[]
for m in range(60):
 tt=(m+.48)*48;lo=int(tt);f=tt-lo
 amotion.append([(motion[lo][j][0]*(1-f)+motion[lo+1][j][0]*f,motion[lo][j][1]*(1-f)+motion[lo+1][j][1]*f) for j in range(60)])
for m,points in enumerate(amotion):
 assert (sum(1 for _,y in points if y>40),sum(1 for _,y in points if abs(y)<=40),sum(1 for _,y in points if y<-40))==(m,1,59-m), 'AOD minute count changed'
for j in range(60):
 for k,c in enumerate('xy'):ref(aodmath,f'hopa_{c}{j}',table([amotion[m][j][k] for m in range(60)],'[MINUTE]',0,1))
 g=group(aod,f'AmbientBall_{j}',231,231,18,18)
 xf(g,'x',f'231+{r(f"hopa_x{j}")}');xf(g,'y',f'231+{r(f"hopa_y{j}")}')
 q=elem(g,'Condition');es=elem(q,'Expressions')
 for n,expr,radius,ink,stroke in [('future',f'{r(f"hopa_y{j}")}<-40',5.3,5,1.4),('elapsed',f'{r(f"hopa_y{j}")}>40',4.3,6,0),('current',f'{r(f"hopa_y{j}")}>=-40&&{r(f"hopa_y{j}")}<=40',6.4,1,2)]:
  elem(es,'Expression',name=n).text=expr
  z=elem(elem(q,'Compare',expression=n),'PartDraw',x=0,y=0,width=18,height=18)
  e=elem(z,'Ellipse',x=fmt(9-radius,2),y=fmt(9-radius,2),width=fmt(radius*2,2),height=fmt(radius*2,2))
  elem(e,'Stroke',color=color(ink),thickness=stroke) if stroke else elem(e,'Fill',color=color(ink))
calendar(ambient,1)
# Optional native data provider uses the blank interior above the hour, hidden on AOD.
slot=elem(scene,'ComplicationSlot',slotId=1,displayName='provider',x=89,y=171,width=64,height=20,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
elem(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
elem(slot,'BoundingRoundBox',x=0,y=0,width=64,height=20,cornerRadius=10);variant(slot,0)
for typ,expression in [('SHORT_TEXT','[COMPLICATION.TEXT]'),('RANGED_VALUE','textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')]:
 c=elem(slot,'Complication',type=typ)
 text=elem(elem(c,'PartText',x=0,y=0,width=64,height=20),'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
 font=elem(text,'Font',family='SYNC_TO_DEVICE',size=13,color='#000000')
 template=elem(font,'Template');template.text='%s';elem(template,'Parameter',expression=expression)
c=elem(slot,'Complication',type='MONOCHROMATIC_IMAGE')
elem(elem(c,'PartImage',x=23,y=1,width=18,height=18,tintColor='#000000'),'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
elem(slot,'Complication',type='EMPTY')
E.indent(W);E.ElementTree(W).write(args.output,encoding='utf-8')
# semantic contract: 60 actual source beads, phase and ambient count across all minutes
contract=E.Element('WffContract',version='1')
for minute in range(60):
 for mode in ('ACTIVE','AMBIENT'):
  s=elem(contract,'Scenario',id=f'{mode.lower()}-{minute}',mode=mode,time=(f'10:{minute:02}:{minute:02}.480' if mode=='ACTIVE' else f'10:{minute:02}:00'),date='2026-12-29',zone='Asia/Almaty')
  elem(s,'Set',name='DAY_OF_WEEK',type='number',value=3);elem(s,'Set',name='DAY',type='number',value=29)
  for name in ['Active','Ambient']:
   elem(s,'Visible',id=name,select=f"//Group[@name='{name}']",count=int(name.upper()==mode))
  prefix='hopa_'
  points=amotion[minute]
  if mode=='AMBIENT':
   for j in (0,9,23,48,59):
    for k,c in enumerate('xy'):
     elem(s,'Reference',name=f'{prefix}{c}{j}',equals=fmt(points[j][k]),epsilon=.11)
  n='ActiveBall_' if mode=='ACTIVE' else 'AmbientBall_'
  counts=[('supply',sum(1 for _,y in points if y<-46)),('arrived',sum(1 for _,y in points if y>=50))] if mode=='ACTIVE' else [('elapsed',minute),('current',1)]
  for branch,count in counts:
   elem(s,'Visible',id=branch,select=f"//Group[starts-with(@name,'{n}')]/Condition/Compare[@expression='{branch}']/PartDraw",count=count)
  elem(s,'Visible',id='sixty-balls',select=f"//Group[starts-with(@name,'{n}')]",count=60)
E.indent(contract);E.ElementTree(contract).write(args.contract,encoding='utf-8')
print('Segments:',sum(len(x)-1 for x in indices),'max:',max(map(len,indices)), 'XML size:', args.output.stat().st_size)
