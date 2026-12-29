#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Evaluate actual emitted WFF XML and compare native host raster reconstruction to approved source."""
import argparse,calendar,datetime as dt,json,math,os,subprocess,tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image
import numpy as np
import gen
ROOT=Path(__file__).resolve().parents[1]
def ast(e):return {'t':e.tag,'a':e.attrib,'text':(e.text or '').strip(),'c':[ast(c) for c in e]}
def label(date):
 d=dt.date.fromisoformat(date)
 return f'{gen.WEEK[(d.weekday()+1)%7]} {gen.MONTH[d.month-1]} {d.day}'
def raster(svg,png):
 listfile=svg.with_name(svg.stem+'-jobs.json');listfile.write_text(json.dumps([[str(svg),str(png)]]));subprocess.run(['node',str(ROOT/'source/sharp-raster.cjs'),str(listfile)],check=True);listfile.unlink()
def main():
 a=argparse.ArgumentParser();a.add_argument('--out',type=Path);args=a.parse_args()
 t=dt.date(2026,1,1)
 # For all minutes, evaluate both modes over all 3 palettes and date lengths,
 # plus every valid date in two calendar years and sub-second pendulum edges.
 fixtures=[]
 for m in range(1440):
  for aod in (0,1):fixtures.append(dict(time=m*60+(m%60)+.371,theme=m%3,ambient=aod,date=(t+dt.timedelta(days=m%730)).isoformat()))
 for offset in range(730):fixtures.append(dict(time=0,theme=offset%3,ambient=offset%2,date=(t+dt.timedelta(days=offset)).isoformat()))
 for i in range(481):fixtures.append(dict(time=i/4,theme=i%3,ambient=0,date='2026-12-28'))
 named=[]
 for theme in range(3):
  for aod in (0,1):named.append(dict(name=f'theme{theme}_aod{aod}',time=10*3600+8*60+30,theme=theme,ambient=aod,date='2026-12-28'))
 named.extend(dict(name=name,time=t,theme=theme,ambient=0,date=date) for name,t,theme,date in [
  ('left',0,0,'2026-01-01'),
  ('right',60,0,'2026-10-31'),('return',90,1,'2026-03-09'),
  ('fraction',10*3600+8*60+29.5,0,'2026-12-28'),
  ('odd_fraction',23*3600+59*60+5.5,2,'2028-02-29'),
  ('midnight',86399.99,2,'2026-12-31'),('odd_sample1',1,0,'2026-12-28'),('odd_sample15',15,0,'2026-12-28'),('odd_sample29',29,0,'2026-12-28'),('odd_sample31',31,1,'2026-12-28'),('odd_sample59',59,2,'2026-12-28')])
 # Proof of exact static-top split and visual continuity over all 120 seconds.
 for i in range(120001):
  sec=i/1000;u=sec%120/60;x=168+144*(1-abs(u-1))
  pa=min(.71,94/(x-60));pb=min(.66,88/(420-x))
  assert 168-1e-9<=x<=312+1e-9
  assert min(350-pa*(x+2),350-pb*(482-x))>gen.SPLIT+3
  assert min(350-80*pb-81*pa,350-81*pa)>gen.SPLIT
  f=(sec%60) if int(sec//60)%2==0 else 60-sec%60
  assert abs((168+2.4*f)-x)<1e-9
  assert 0<=int(math.floor(f/2))<=30
 for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE'):
  for aod in (0,1):
   for txt,title in (('',''),('84','Battery'),('7.2 km','Distance')):
    fixtures.append(dict(time=10*3600+8*60+30,theme=0,ambient=aod,date='2026-12-28',providerType=typ,providerText=txt,providerTitle=title))
 fixtures+=named
 with tempfile.TemporaryDirectory(prefix='crosslight-proof-') as tmp:
  tmp=Path(tmp);assets=tmp/'assets/res/drawable-nodpi';assets.mkdir(parents=True)
  src=ROOT/'res/drawable-nodpi'
  for p in src.iterdir():
   if p.suffix=='.png':(assets/p.name).symlink_to(p)
   if p.suffix=='.webp':
    with Image.open(p) as im:im.save(assets/(p.stem+'.png'))
  ar=tmp/'ast.json';ar.write_text(json.dumps(ast(ET.parse(ROOT/'res/raw/watchface.xml').getroot())))
  fs=tmp/'fixtures.json';fs.write_text(json.dumps(fixtures))
  out=args.out or tmp/'render';out.mkdir(parents=True,exist_ok=True)
  subprocess.run(['node',str(ROOT/'source/wff-proof.cjs'),str(tmp/'assets'),str(ar),str(fs),str(out)],check=True)
  # Exact source art and decoded native XML art compared at 480 logical pixels.
  scores=[]
  for f in named:
   actual=out/(f['name']+'.png');raster(out/(f['name']+'.svg'),actual)
   orig=out/(f['name']+'-original.svg');orig.write_text(gen.original(dict(time=f['time'],theme=f['theme'],ambient=f['ambient'],date=label(f['date'])),'full',960))
   ref=out/(f['name']+'-original.png');raster(orig,ref)
   with Image.open(actual) as im: a1=np.array(im.convert('RGBA').resize((480,480),Image.Resampling.LANCZOS),dtype=np.int16)
   with Image.open(ref) as im: b1=np.array(im.convert('RGBA').resize((480,480),Image.Resampling.LANCZOS),dtype=np.int16)
   mask=b1[:,:,3]>=250
   diff=np.abs(a1[:,:,:3]-b1[:,:,:3])[mask]
   score=float(diff.mean());scores.append(score)
   print(f'{f["name"]}: mean delta={score:.4f}/255 p99={np.percentile(diff,99):.2f} lit={np.mean(np.max(a1[:,:,:3],axis=2)>10)*100:.2f}%')
   if f['ambient']:assert score<3 and np.mean(np.max(a1[:,:,:3],axis=2)>10)<.15
   else:assert score<4.0
  print(f'Max mean RGB delta {max(scores):.4f}/255; 120001 analytic sweep/split assertions')
if __name__=='__main__':main()
