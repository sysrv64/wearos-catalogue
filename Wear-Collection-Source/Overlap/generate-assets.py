#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Pinned and atomic generation of face resources. Normal invocation verifies each asset."""
import argparse,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
MANIFEST=ROOT/'generated-assets.json'
def record(path,base):
 r={'path':path.relative_to(base).as_posix()}
 if path.suffix=='.png':
  with Image.open(path) as im:
   im=im.convert('RGBA');r.update(width=im.width,height=im.height,rgba_sha256=hashlib.sha256(im.tobytes()).hexdigest())
 else:r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
 return r
def main():
 p=argparse.ArgumentParser();p.add_argument('--verify-only',action='store_true');p.add_argument('--refresh-approved-manifest',action='store_true')
 p.add_argument('--proof-dir',type=Path);a=p.parse_args()
 if a.verify_only:
  for r in json.loads(MANIFEST.read_text())['files']:
   if record(ROOT/r['path'],ROOT)!=r:raise RuntimeError('Asset mismatch '+r['path'])
  print('Overlap: every generated resource verified');return
 with tempfile.TemporaryDirectory(prefix='overlap-assets-') as tmp:
  stage=Path(tmp)
  subprocess.run(['node',str(ROOT/'source/concept/native-assets.cjs'),str(stage)],check=True)
  for f in (stage/'res/drawable-nodpi').glob('*.png'):
   if f.name=='preview.png':continue
   with Image.open(f) as im:
    scale=2 if 'overlap_digit_' in f.name or 'overlap_colon_' in f.name else 1
    im.convert('RGBA').resize((im.width*scale//3,im.height*scale//3),Image.Resampling.LANCZOS).save(f,optimize=True)
  subprocess.run([sys.executable,str(ROOT/'source/fonts.py'),str(stage)],check=True)
  records=[record(f,stage) for f in sorted((stage/'res').rglob('*')) if f.is_file()]
  if a.refresh_approved_manifest:
   MANIFEST.write_text(json.dumps({'schema':1,'face':'Overlap','entrypoint':'generate-assets.py','files':records},indent=2)+'\n')
  elif records!=json.loads(MANIFEST.read_text())['files']:
   raise RuntimeError('Generated output differs from approved pixel/font hashes')
  for r in records:
   target=ROOT/r['path'];target.parent.mkdir(exist_ok=True,parents=True)
   temp=target.with_name(target.name+'.generated.tmp');temp.write_bytes((stage/r['path']).read_bytes());os.replace(temp,target)
  if a.proof_dir:
   a.proof_dir.mkdir(parents=True,exist_ok=True)
   for n in ['active-concept.png','ambient-concept.png']:
    (a.proof_dir/n).write_bytes((stage/n).read_bytes())
 print('Overlap: generated and verified',len(records),'resources')
if __name__=='__main__':main()
