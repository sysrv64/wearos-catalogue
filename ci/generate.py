#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""CI dispatcher; all actual generation is face-local, never implemented here."""
import argparse, json, subprocess, sys, hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--face',action='append');p.add_argument('--clean-required',action='store_true');p.add_argument('--jobs',type=int,default=1);a=p.parse_args()
 if not 1<=a.jobs<=4:raise ValueError('jobs must be 1–4')
 root=a.source.resolve();catalog=json.loads((root/'catalog.json').read_text())['faces']
 def generate(face):
  folder=root/Path(face['metadata']).parent
  m=json.loads((folder/'generated-assets.json').read_text());assert m['schema']==1
  size=0
  # Some procedural faces regenerate authored XML and semantic contracts as
  # well as binary assets. These remain source-bound verifier inputs, so
  # check before and after generation rather than deleting them.
  source_outputs=m.get('source_outputs',[])
  def check_source_outputs():
   seen=set()
   for x in source_outputs:
    rel=Path(x['path']);path=folder/rel
    assert not rel.is_absolute() and '..' not in rel.parts and rel.as_posix() not in seen
    assert not path.is_symlink() and path.resolve().is_relative_to(folder)
    assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==x['sha256'],str(path)
    seen.add(rel.as_posix())
  check_source_outputs()
  for x in m['files']:
   path=folder/x['path'];assert not path.is_symlink()
   if a.clean_required and path.exists():raise RuntimeError('Generated asset present in clean input: '+str(path.relative_to(root)))
  subprocess.run([sys.executable,str(folder/'generate-assets.py')],cwd=root,check=True)
  check_source_outputs()
  for x in m['files']:
   path=folder/x['path']
   if 'rgba_sha256' in x:
    with Image.open(path) as im:
     assert im.size==(x['width'],x['height'])
     assert hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest()==x['rgba_sha256'],str(path)
   else:assert hashlib.sha256(path.read_bytes()).hexdigest()==x['sha256'],str(path)
   size+=path.stat().st_size
  print(folder.name, len(m['files']), 'verified',flush=True)
  return len(m['files']),size
 selected=[f for f in catalog if not a.face or f['id'] in a.face or Path(f['metadata']).parent.name in a.face]
 with ThreadPoolExecutor(max_workers=a.jobs) as workers:
  results=list(workers.map(generate,selected))
 total=sum(x[0] for x in results);size=sum(x[1] for x in results)
 if not total:raise RuntimeError('No generated assets')
 print('Verified regenerated assets',total,'bytes',size)
if __name__=='__main__':main()
