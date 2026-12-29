#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Host-evaluate actual WFF expressions and compare source-equivalent previews."""
from pathlib import Path
import json,subprocess,tempfile,math,sys
import xml.etree.ElementTree as ET
from PIL import Image
import numpy as np
from generate import ROOT,DIAL,CROPS,BASE,measure
def node(x):
 return {'tag':x.tag,'a':dict(x.attrib),'text':x.text or '', 'children':[node(y) for y in x]}
def render_svg(src,dst):
 subprocess.run(['inkscape',str(src),f'--export-filename={dst}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def main():
 out=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'previews'
 out.mkdir(parents=True,exist_ok=True)
 tree=ET.parse(ROOT/'res/raw/watchface.xml').getroot()
 fixtures=[]
 for h,m,s,d in [(10,9,34,24),(0,0,0,31),(3,15,0,31),(6,30,0,31),(11,11,0,31),(23,59,59,31)]:
  for aod in (False,True):
   name=('default' if h==10 else f'{h:02}{m:02}')+('-aod' if aod else '-active')
   fixtures.append(dict(name=name,h=h,m=m,s=s,date=d,theme='sage',aod=aod))
 for name,theme,mode,system24 in [('steel-active','steel','h24',True),('mono-aod','mono','h24',True),('12h-active','sage','h12',False),('system12-aod','sage','device',False)]:
  fixtures.append(dict(name=name,h=22,m=9,s=34,date=24,theme=theme,aod=name.endswith('aod'),format=mode,system24=system24))
 data={'xml':node(tree),'metrics':{c:list(g[1:]) for c,g in DIAL.items()},'crops':CROPS,'base':BASE,'fixtures':fixtures}
 # Analytic clearance of optional provider from the actual carrier sweep.
 slot=tree.find('./Scene/ComplicationSlot');x,y,w,h=map(float,[slot.get(k) for k in ('x','y','width','height')])
 for i in range(3601):
  a=math.radians(-90+i/20);cx,cy=240+124*math.sin(a),253-124*math.cos(a)
  dist=math.hypot(max(x-cx,0,cx-x-w),max(y-cy,0,cy-y-h))
  assert dist>=44,('provider intersects carriage',i,dist)
 assert y+h<=306 and y>=263
 with tempfile.TemporaryDirectory(prefix='escapement-layout-') as temp:
  tmp=Path(temp);src=tmp/'input.json';src.write_text(json.dumps(data))
  subprocess.run(['node',str(ROOT/'source/check-expressions.cjs'),str(src),str(tmp),str(ROOT/'res/drawable-nodpi')],check=True)
  exe=tmp/'concept';subprocess.run(['c++','-std=c++17','-O2',str(ROOT/'source/concept/Escapement.cpp'),'-o',str(exe)],check=True)
  rows=[]
  for f in fixtures:
   name=f['name'];dst=out/(name+'.png');render_svg(tmp/(name+'.svg'),dst)
   if f.get('format','h24')!='h24':continue
   original=tmp/(name+'-original.svg')
   args=[str(exe),'--size','480','--time',f"{f['h']:02}:{f['m']:02}:{f['s']:02}",'--date',str(f['date']),'--palette',str({'sage':0,'steel':1,'mono':2}[f['theme']])]
   if f['aod']:args.append('--aod')
   with original.open('wb') as fp:subprocess.run(args,check=True,stdout=fp)
   original_png=tmp/(name+'-original.png');render_svg(original,original_png)
   aa=np.array(Image.open(dst).convert('RGBA'),dtype=np.int16);bb=np.array(Image.open(original_png).convert('RGBA'),dtype=np.int16)
   yy,xx=np.indices((480,480));sel=(xx+.5-240)**2+(yy+.5-240)**2<=239**2
   diff=np.abs(aa[:,:,:3]-bb[:,:,:3])[sel]
   mae=float(diff.mean());changed=float(np.mean(diff.max(axis=1)>20)*100)
   rows.append((name,mae,changed))
   # Native vector/pixel-antialias differences allowed, not displaced geometry.
   assert mae<3.0 and changed<4.0,(name,mae,changed)
  for name,mae,changed in rows:print(f'{name}: mean RGB delta {mae:.3f}/255; >20 delta {changed:.3f}%')
 print('All source-equivalent comparisons and provider bounds passed. Not device rendering.')
if __name__=='__main__':main()
