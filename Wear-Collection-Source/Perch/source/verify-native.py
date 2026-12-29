#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Host expression and raster proof for the actual authored WFF XML."""
from pathlib import Path
from xml.etree import ElementTree as E
from PIL import Image,ImageChops
import argparse,base64,io,json,subprocess,tempfile,hashlib,itertools,math
ROOT=Path(__file__).resolve().parents[1]
def element(x):
 return {'t':x.tag,'a':x.attrib,'c':[element(i) for i in x],'text':x.text.strip() if x.text else ''}
def main():
 p=argparse.ArgumentParser();p.add_argument('--assets',type=Path,default=ROOT/'res/drawable-nodpi');p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 model=json.loads(subprocess.check_output(['node',str(ROOT/'source/model.cjs')]))
 colors=set(c.lower() for row in model['palettes'] for c in row)
 colors|={'#a6a99d','#a6ba9c','#142015','#192219'}
 options={}
 for source in a.assets.glob('*.png'):
  if source.stem=='preview':continue
  with Image.open(source) as im:
   alpha=im.convert('RGBA').getchannel('A');out={}
   for color in colors:
    picture=Image.new('RGBA',im.size,color);picture.putalpha(alpha);b=io.BytesIO();picture.save(b,format='PNG')
    out[color]=base64.b64encode(b.getvalue()).decode()
   options[source.stem]=out
 payload={'scene':element(E.parse(ROOT/'res/raw/watchface.xml').getroot().find('Scene')),'palettes':model['palettes'],'colors':options}
 with tempfile.TemporaryDirectory(prefix='perch-proof-') as tmp:
  modelpath=Path(tmp)/'native.json';modelpath.write_text(json.dumps(payload))
  result=subprocess.run(['node',str(ROOT/'source/verify-native.cjs'),str(modelpath),str(a.out)],check=True,stdout=subprocess.PIPE,text=True)
  print(result.stdout)
 comparisons={}
 for native in sorted(a.out.glob('*-native.svg')):
  stem=native.stem.replace('-native','')
  paths={}
  for mode in ('native','reference'):
   svg=a.out/(stem+'-'+mode+'.svg');png=svg.with_suffix('.png')
   subprocess.run(['inkscape',str(svg),'--export-filename='+str(png)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   paths[mode]=png
  with Image.open(paths['native']) as n,Image.open(paths['reference']) as r:
   n=n.convert('RGB');r=r.convert('RGB');d=ImageChops.difference(n,r)
   hist=d.histogram()
   mae=sum((i%256)*v for i,v in enumerate(hist))/(480*480*3)
   px=sum(1 for q in d.getdata() if max(q)>20)/(480*480)
   comparisons[stem]={'mean_rgb_delta':round(mae,6),'fraction_pixels_max_rgb_delta_gt20':round(px,6)}
   if mae>0.65 or px>.018:raise RuntimeError(f'Source-equivalent render differs: {stem} {mae}, {px}')
 (a.out/'verification.json').write_text(json.dumps({'native_expressions':json.loads(result.stdout),'raster_proof':comparisons},indent=2)+'\n')
 print(json.dumps(comparisons,indent=2))
if __name__=='__main__':main()
