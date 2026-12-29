#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Render actual XML geometry/state and compare to the original pure-CJS SVG."""
from pathlib import Path
import argparse,json,subprocess,tempfile,sys
import xml.etree.ElementTree as ET
from PIL import Image,ImageChops,ImageStat
import gen
ROOT=Path(__file__).resolve().parents[1]
def node(e):return dict(t=e.tag,a=e.attrib,c=[node(x) for x in e],text=e.text.strip() if e.text else '')
def png(svg,dest):
 subprocess.run(['inkscape',str(svg),f'--export-filename={dest}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def check(path):
 with Image.open(path) as im:
  rgba=im.convert('RGBA');bg=Image.new('RGBA',rgba.size,(0,0,0,255));bg.alpha_composite(rgba);return bg.convert('RGB')
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--quick',action='store_true');a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='carry-qa-') as td:
  d=a.out or Path(td);d.mkdir(parents=True,exist_ok=True)
  xml=ET.parse(ROOT/'res/raw/watchface.xml').getroot();assert not list(xml.iter('Reference'))
  cfg=xml.find('UserConfigurations');assert len(cfg)==1 and len(cfg[0])==3
  assert all(len(c.get('colors').split())==5 for c in cfg[0])
  assert len(list(xml.iter('ComplicationSlot')))==1
  fixtures=[]
  for theme in range(3):
   for ambient in range(2):fixtures.append(dict(name=f'theme{theme}-aod{ambient}',time=36574.2,theme=theme,ambient=ambient,day=28,weekday=0,temperature=4,low=-2,high=8))
  for t,n in [(13*3600-.1,'before-flyback'),(13*3600+.17,'during-flyback'),(13*3600+.7,'after-flyback'),(36580.16,'seal'),(0.21,'midnight')]:
   fixtures.append(dict(name=n,time=t,ambient=0,theme=0,weekday=6))
  # Weather variants exercise extremes and absent/stale values without inventing data.
  for i in range(16):fixtures.append(dict(name=f'weather{i:02}',time=36574.2,weatherCondition=i,temperature=-12))
  fixtures += [dict(name='unavailable',time=36574.2,weatherAvailable=False),dict(name='stale',time=36574.2,weatherError=True),dict(name='extreme-temp',time=36574.2,temperature=199,low=175,high=201),dict(name='provider',time=36574.2,providerType='RANGED_VALUE',providerText='84%',providerTitle='BATT'),dict(name='provider-aod',time=36574.2,providerType='SHORT_TEXT',providerText='72',providerTitle='BPM',ambient=1)]
  compare=[f for f in fixtures if f['name'].startswith('theme') or f['name'] in ('before-flyback','during-flyback','after-flyback','seal','midnight')]
  if not a.quick:
   # All wall-clock minutes in active and AOD; sub-second motion states near
   # every boundary; all representational weather temperature widths.
   fixtures.extend(dict(time=i*60+34.5,ambient=j,theme=i%3,day=i%31+1,weekday=i%7,temperature=i%299-99) for i in range(1440) for j in range(2))
   fixtures.extend(dict(time=i*3600+59*60+59.5+t/100,theme=i%3) for i in range(12) for t in range(50))
   fixtures.extend(dict(time=i*3600+t/100,theme=i%3) for i in range(12) for t in range(80))
  (d/'ast.json').write_text(json.dumps(node(xml)))
  (d/'fixtures.json').write_text(json.dumps(fixtures))
  subprocess.run(['node',str(ROOT/'source/wff-proof.cjs'),str(ROOT),str(d/'ast.json'),str(d/'fixtures.json'),str(d)],check=True)
  results=[]
  for f in fixtures:
   if not f.get('name'):continue
   name=f['name'];svg=d/(name+'.svg');png(svg,d/(name+'.png'))
   if f not in compare:continue
   opts={k:v for k,v in f.items() if k in ('time','theme','ambient','day','weekday','temperature','low','high')};opts['animate']=not f.get('ambient',False)
   src=d/(name+'-concept.svg');src.write_text(gen.original_svg(opts,960));png(src,d/(name+'-concept.png'))
   img,ref=check(d/(name+'.png')),check(d/(name+'-concept.png'))
   diff=ImageChops.difference(img,ref);mean=sum(ImageStat.Stat(diff).mean)/3
   down=img.resize((480,480));area=sum(1 for r,g,b in down.get_flattened_data() if max(r,g,b)>10)/(480*480)
   results.append((name,mean,area))
  for name,mean,area in results:print(f'{name}: RGB mean absolute difference {mean:.3f}/255; lit {100*area:.2f}%')
  assert max(r[1] for r in results)<3.5,'Proof deviates materially from concept.'
  print('All margins, palette, calendar, weather availability and flyback fixture expressions finite. Host model only.')
if __name__=='__main__':main()
