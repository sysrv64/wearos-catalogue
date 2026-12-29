#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise emitted WFF scene, not an independently styled approximation."""
import argparse,json,subprocess,xml.etree.ElementTree as E
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
def tree(e):return {'tag':e.tag,'a':e.attrib,'text':e.text.strip() if e.text else '', 'children':[tree(child) for child in e]}
def main():
    p=argparse.ArgumentParser();p.add_argument('--assets',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--xml',type=Path,default=ROOT/'res/raw/watchface.xml');a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    model=a.out/'scene.json';model.write_text(json.dumps(tree(E.parse(a.xml).getroot())))
    subprocess.run(['node',str(ROOT/'source/verify-native.cjs'),str(model),str(a.assets.resolve()),str(a.out.resolve())],check=True)
    rows=[]
    for orig in sorted(a.out.glob('*-original.png')):
        native=orig.with_name(orig.name.replace('-original','-native'))
        x=np.array(Image.open(orig).convert('RGB'),dtype=np.float32)
        y=np.array(Image.open(native).convert('RGB'),dtype=np.float32)
        yy,xx=np.ogrid[:480,:480];inside=(xx-239.5)**2+(yy-239.5)**2<=238**2
        dist=np.abs(x-y)[inside]
        rows.append(dict(fixture=orig.stem.removesuffix('-original'),rgb_mae=round(float(dist.mean()),4),pixels_any_rgb_delta_gt32=round(float((dist.max(1)>32).mean()),6)))
    report=json.loads((a.out/'math.json').read_text());report['raster']=rows
    (a.out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
