#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent source-math expectations, not evaluations of emitted WFF."""
import math,xml.etree.ElementTree as E
from pathlib import Path
R=Path(__file__).resolve().parents[1]
W=E.Element('WffContract',version='1')
def n(p,t,**kw):return E.SubElement(p,t,{k:str(v) for k,v in kw.items()})
def visible(p,name,count):
 n(p,'Visible',select=f"//*[@name='{name}']",count=count)
def attr(p,name,target,v,eps='0.0001'):
 n(p,'Attribute',select=f"//*[@name='{name}']",target=target,equals=v,epsilon=eps)
def ramp(t,a,b):
 u=min(1,max(0,(t-a)/(b-a)))
 return u*u*(3-2*u)
def model(h,m,s,still):
 T=30 if still else h*3600+m*60+s;t=T%60
 rise=ramp(t,57.3,60);drop=ramp(t,0,2.7);u=rise+1-drop
 f=1 if rise>0 else -1 if drop<1 else 0
 reach=math.sin(math.pi*u)
 blink=max(1-ramp(abs(t%5-3),.035,.16),1-ramp(min(t,60-t),.24,.52))
 rock=.06*math.sin(T*math.tau/5);bob=4*math.sin(T*math.tau/4)
 x=241+math.sin(T*math.tau/6)*5;hx=x-6+6*f*reach;hy=249+bob+20*u;by=374+bob
 px=x+(240-x)*u+f*(160*reach+22*math.sin(math.tau*u))
 py=by+(82-by)*u-12*reach-14*math.sin((u-.55)*math.pi)*reach+24*ramp(u,.65,.85)*(1-ramp(u,.85,1))
 radius=33+(8.8-33)*ramp(u,0,.82)
 flare=math.exp(-(min(t,60-t)*5)**2)
 return dict(x=x,hx=hx,hy=hy,rock=rock,bob=bob,by=by,px=px,py=py,rad=radius,blink=blink,f=f,u=u,reach=reach,flare=flare)
samples=[(18,29,54),(18,29,57.299),(18,29,57.3),(18,29,58.8),(18,29,59.99),(18,30,0),(18,30,.24),(18,30,.52),(18,30,1.2),(18,30,2.7),(18,30,3),(18,30,3.16),(18,30,7.5),(0,0,0),(23,59,59.999),(12,0,0),(9,59,59),(1,1,1),(10,0,0),(22,22,22),(6,18,24)]
for i,(h,m,s) in enumerate(samples):
 ss=int(s);ms=round(1000*(s-ss));clock=f'{h:02}:{m:02}:{ss:02}.{ms:03}'
 for ambient in [False,True]:
  q=n(W,'Scenario',id=f'case-{i}-{"ambient" if ambient else "live"}',mode='AMBIENT' if ambient else 'ACTIVE',time=clock)
  prefix='Ambient' if ambient else 'Active'
  visible(q,'Active',0 if ambient else 1);visible(q,'Ambient',1 if ambient else 0)
  visible(q,'Pearl',0 if ambient else 1);visible(q,'SleepingOtter',1 if ambient else 0);visible(q,'SleepingPearl',1 if ambient else 0)
  hhmm=f'{h:02}{m:02}'
  n(q,'Resources',select=f"//Group[@name='{prefix}Clock']//Image",equals=' '.join(f'pip_digit_{int(ambient)}_{v}' for v in hhmm))
  if ambient: continue
  state=model(h,m,s,False);b=state
  attr(q,'Pearl','x',b['px']-87);attr(q,'Pearl','y',b['py']-87);attr(q,'Pearl','scaleX',b['rad']/33)
  attr(q,'Head','x',b['hx']-144);attr(q,'Head','y',b['hy']-111)
  attr(q,'Head','angle',math.degrees(-.086+b['rock']+.12*b['f']*b['reach']))
  c=b['blink']>0.84
  visible(q,'LeftClosed',int(c));visible(q,'RightClosed',int(c));visible(q,'LeftOpen',int(not c));visible(q,'RightOpen',int(not c))
  if b['flare']>1e-7: attr(q,'MinuteFlash','alpha',255*b['flare'])
  attr(q,'ActiveDigit0','angle',math.degrees((-.776+(.067 if hhmm[0]=='1' else 0))*.85))
# Alternate colours are real rendered tint roles, not unused options.
for p,col in [('moonlight','#EAF8FF'),('mint','#E7FFE9')]:
 q=n(W,'Scenario',id=p,mode='ACTIVE',time='18:30:00')
 n(q,'Set',name='CONFIGURATION.palette',type='string',value=p)
 n(q,'Attribute',select="//Group[@name='ActiveDigit0']//PartImage",target='tintColor',equals=col)
 visible(q,'Pearl',1)
# A still setting suppresses movement while time remains live.
q=n(W,'Scenario',id='still-mode',mode='ACTIVE',time='18:30:00')
n(q,'Set',name='CONFIGURATION.motion',type='string',value='still')
b=model(18,30,0,True)
attr(q,'Pearl','x',b['px']-87);attr(q,'Pearl','y',b['py']-87);attr(q,'Pearl','scaleX',1)
n(q,'Resources',select="//Group[@name='ActiveClock']//Image",equals='pip_digit_0_1 pip_digit_0_8 pip_digit_0_3 pip_digit_0_0')
q=n(W,'Scenario',id='preview',mode='PREVIEW',time='metadata')
n(q,'Resources',select="//Group[@name='ActiveClock']//Image",equals='pip_digit_0_1 pip_digit_0_8 pip_digit_0_2 pip_digit_0_9')
visible(q,'Ambient',0);visible(q,'Pearl',1)
E.indent(W)
E.ElementTree(W).write(R/'source/verity-contract.xml',encoding='utf-8',xml_declaration=True)
