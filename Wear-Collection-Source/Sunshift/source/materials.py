"""Vectorized reproduction of Sunshift.cpp's material, light, ray and capsule SDF layers.
No fixed hands/colors/date embedded in dial; each layer is composited dynamically by WFF.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math
N=960
Y,X=np.mgrid[0:N,0:N].astype(np.float32)
X=(X+.5)*480/N-240; Y=(Y+.5)*480/N-240
R=np.hypot(X,Y)
def sat(x):return np.clip(x,0,1)
def smooth(a,b,t):
 z=sat((t-a)/(b-a)); return z*z*(3-2*z)
def mix(a,b,t):
 a=np.asarray(a,dtype=np.float32);b=np.asarray(b,dtype=np.float32)
 return a+(b-a)*np.asarray(t)[...,None]
def rgb(c):return np.array(c,dtype=np.float32)
grain=np.random.default_rng(480).uniform(-.5,.5,(N,N)).astype(np.float32)
palettes={
 'dark':((9,21,38),(48,80,103),(17,40,67),(93,136,161),(238,247,255),False),
 'light':((152,185,211),(230,238,247),(125,161,200),(205,231,244),(30,50,68),True),
 'graphite':((14,16,21),(51,51,59),(26,28,32),(80,82,91),(238,247,255),False),
 'sandstone':((206,190,163),(243,232,210),(184,161,140),(235,213,189),(30,50,68),True)
}
def rgba(c,a):
 c=np.broadcast_to(c,(N,N,3));return Image.fromarray(np.dstack([np.clip(c,0,255).astype('uint8'),np.clip(a*255,0,255).astype('uint8')]),'RGBA')
def dial(name,day=True):
 lo,hi,llo,lhi,pearl,light=palettes[name]
 along=-Y;side=X;facing=along/np.maximum(R,.001);far=240-along;sd=np.hypot(X,Y+222)
 glow=sat(1-sd/125)**2;radial=sat(.46+.49*along/240) if day else sat(.4+.22*(-Y)/240)
 rim=smooth(145.55,146.35,R)
 floor=mix(lo,hi,radial);ledge=mix(llo,lhi,radial);c=mix(floor,ledge,rim)
 innerShade=.10*sat(1-np.abs(R-146)/10)*(1-rim)
 c*= (1-innerShade-.085*smooth(218,250,R))[...,None]
 c+=rgb((72,76,86))* (smooth(1.3,.2,np.abs(R-147))*(.2+.6*np.maximum(0,-facing)))[...,None]
 if day:
  beam=np.exp(-(side/(40+.22*far))**2)*sat(1-far/347)**2;halo=np.exp(-(side/96)**2)*smooth(6,260,along)
  if light:
   c=mix(c,(255,226,167),.59*beam+.45*halo);c+=rgb((34,21,18))*glow[...,None]
  else:
   c=mix(c,(213,104,61),.55*beam+.26*halo);c+=rgb((89,72,23))*glow[...,None]
  q=np.arctan2(side,222-along)
  rays=(.5+.5*np.cos(q*24))**4*smooth(1.5,0,np.abs(q))
  strength=smooth(10,18,sd)*smooth(83,14,sd)*(R>150)*(along>126)*(sd<94)*rays
  if light:c=mix(c,(255,153,49),strength*.42)
  else:c+=rgb((78,68,34))*strength[...,None]
  c+=rgb((48,36,27))*np.exp(-sd*.076)[...,None]
  for rr,co in [(11.75,(239,110,15) if light else (255,207,90)),(9.65,(255,180,34) if light else (255,237,159)),(8.25,(252,127,5) if light else (255,253,231))]:
   c=mix(c,co,sat(rr-sd))
 c+=grain[...,None]*7
 return rgba(c,sat(.5+(240-R)*N/480))
def baton(st,en,wd,light=False,shade=False,outline=False,blur=5):
 # canonical noon orientation, exact signed distance from the source capsule
 along=-Y; side=X; d=np.hypot(side,along-np.clip(along,st,en)); q=wd-d
 if shade:return rgba(np.zeros(3),smooth(-blur,blur,q)*(.60 if not light else .42))
 if outline:
  a=sat(2.3-np.abs(-q+1.65));fill=sat(.5+q)*.099
  return rgba((155,174,193),np.maximum(a,fill))
 paint=rgb((30,50,68) if light else (238,247,255))
 edge=smooth(3,0,q)
 # side-lit bevel: luminous shoulder on one edge, darker lower edge.
 spec=(-.72*side+.45*(along-np.clip(along,st,en)))/np.maximum(.001,d)
 lighting=1-edge*.23+edge*spec*.35
 c=paint*lighting[...,None]+rgb((15,10,6))*.46
 return rgba(c,sat(q*N/480+.5))
def generate(D):
 D=Path(D);D.mkdir(exist_ok=True)
 for k in palettes:
  for day in [True,False]:dial(k,day).save(D/f'dial_{k}_{"day" if day else "night"}.png',optimize=True)
 for hand,st,en,wd in [('hour',127,193,13),('minute',28,197,10)]:
  for light in [False,True]:
   name='light' if light else 'dark'
   baton(st,en,wd,light).save(D/f'{hand}_{name}.png')
   baton(st,en,wd,light,shade=True,blur=5 if hand=='hour' else 6).save(D/f'{hand}_shadow_{name}.png')
  baton(st,en,wd,outline=True).save(D/f'{hand}_ambient.png')
def solar(h,m,day):
 ga=2*math.pi/365*(day-1+((h*60+m)-720)/1440)
 de=.006918-.399912*math.cos(ga)+.070257*math.sin(ga)-.006758*math.cos(2*ga)+.000907*math.sin(2*ga)-.002697*math.cos(3*ga)+.00148*math.sin(3*ga)
 eq=229.18*(.000075+.001868*math.cos(ga)-.032077*math.sin(ga)-.014615*math.cos(2*ga)-.040849*math.sin(2*ga))
 ha=math.radians((h*60+m+eq+7.56-720)/4);la=math.radians(43.24)
 el=math.asin(math.sin(la)*math.sin(de)+math.cos(la)*math.cos(de)*math.cos(ha))
 az=180+math.degrees(math.atan2(math.sin(ha),math.cos(ha)*math.sin(la)-math.tan(de)*math.cos(la)))
 sunset=round(720-7.56-eq+4*math.degrees(math.acos((math.sin(math.radians(-.833))-math.sin(la)*math.sin(de))/(math.cos(la)*math.cos(de)))))
 return math.degrees(el),az,sunset
def icons(D):
 D=Path(D)
 # Original geometric sun altitude glyph with sunrise rays and horizon.
 for icon in ['sun_elevation','sunset_icon']:
  size=(168,144) if icon=='sun_elevation' else (168,136)
  im=Image.new('RGBA',size);d=ImageDraw.Draw(im)
  def line(a,b,w=2):d.line([tuple(round(z*4) for z in a),tuple(round(z*4) for z in b)],fill='white',width=round(w*4))
  def circle(x,y,r):d.ellipse(tuple(round(z*4) for z in (x-r,y-r,x+r,y+r)),fill='white')
  if icon=='sun_elevation':
   circle(23,12,4.6)
   for k in range(8):
    a=math.radians(45*k);line((23+6.9*math.sin(a),12-6.9*math.cos(a)),(23+8.4*math.sin(a),12-8.4*math.cos(a)),1.7)
   line((4,24),(31,24));line((4,24),(14,15))
  else:
   d.arc((int(12*4),int(13*4),int(30*4),int(31*4)),180,360,fill='white',width=10)
   line((7,22),(35,22),2.5);line((14,27),(28,27),2.3);line((21,0),(21,8),2);line((17,4),(21,8),1.8);line((25,4),(21,8),1.8)
  im.save(D/(icon+'.png'))
