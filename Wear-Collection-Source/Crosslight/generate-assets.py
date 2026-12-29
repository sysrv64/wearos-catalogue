#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Regenerate Crosslight's exact local masks/preview from source, then verify before publishing."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
def sha_rgba(p):
 with Image.open(p) as im:return im.size,hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest()
def verify(root,entries):
 for r in entries:
  p=root/r['path']
  if not p.is_file():raise RuntimeError('Missing '+r['path'])
  dims,digest=sha_rgba(p)
  if dims!=(r['width'],r['height']) or digest!=r['rgba_sha256']:raise RuntimeError('Generated RGBA does not match manifest: '+r['path'])
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');a=p.parse_args()
 m=json.loads((ROOT/'generated-assets.json').read_text());assert m['schema']==1;entries=m['files']
 if a.verify_only:
  verify(ROOT,entries);print('Crosslight: verified',len(entries),'assets');return
 with tempfile.TemporaryDirectory(prefix='crosslight-regenerate-') as t:
  stage=Path(t)
  subprocess.run([sys.executable,str(ROOT/'source/gen.py'),'--assets','--out',str(stage)],check=True)
  verify(stage,entries)
  for r in entries:
   src=stage/r['path'];dst=ROOT/r['path'];dst.parent.mkdir(parents=True,exist_ok=True)
   tmp=dst.with_name(dst.name+'.generated.tmp');shutil.copyfile(src,tmp);os.replace(tmp,dst)
 print('Crosslight: regenerated and verified',len(entries),'assets')
if __name__=='__main__':main()
