#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Regenerate Detent's exact source-derived WFF sprite assets."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,shutil,subprocess,sys,tempfile
from PIL import Image
ROOT=Path(__file__).resolve().parent
MANIFEST=ROOT/'generated-assets.json'
def records():
 raw=json.loads(MANIFEST.read_text())
 if raw['schema']!=1 or not raw['files']:raise ValueError('Unsupported manifest')
 seen=set()
 for r in raw['files']:
  p=PurePosixPath(r['path'])
  if p.is_absolute() or '..' in p.parts or p.parts[:2]!=('res','drawable-nodpi') or len(p.parts)!=3 or not re.fullmatch(r'[a-z0-9_]+\.png',p.name) or p in seen:
   raise ValueError('Unsafe or duplicate path '+str(p))
  if not re.fullmatch(r'[a-f0-9]{64}',r['rgba_sha256']):raise ValueError('Bad digest')
  seen.add(p)
 return raw['files']
def verify(path,r):
 if not path.is_file() or path.is_symlink():raise ValueError('Missing/unsafe asset '+str(path))
 with Image.open(path) as im:
  rgba=im.convert('RGBA');actual=hashlib.sha256(rgba.tobytes()).hexdigest()
  if rgba.size!=(r['width'],r['height']) or actual!=r['rgba_sha256']:
   raise RuntimeError(f'RGBA or dimensions changed {r["path"]}: {rgba.size}, {actual}')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');a=p.parse_args()
 rs=records()
 if a.verify_only:
  for r in rs:verify(ROOT/r['path'],r)
  print('Detent: verified',len(rs),'assets');return
 with tempfile.TemporaryDirectory(prefix='detent-gen-') as temp:
  out=Path(temp)/'drawable-nodpi'
  subprocess.run([os.environ.get('NODE','node'),str(ROOT/'source/layers.cjs'),str(out)],check=True)
  if json.loads((out/'geometry.json').read_text())!=json.loads((ROOT/'source/geometry.json').read_text()):
   raise RuntimeError('Source sprite geometry changed; regenerate WFF scene explicitly')
  if set(x.name for x in out.glob('*.png'))!={Path(r['path']).name for r in rs}:raise RuntimeError('Generated set changed')
  for r in rs:verify(out/Path(r['path']).name,r)
  # Install only after all generated assets are validated.
  for r in rs:
   dst=ROOT/r['path'];dst.parent.mkdir(parents=True,exist_ok=True)
   if dst.is_symlink() or not dst.resolve().is_relative_to(ROOT):raise RuntimeError('Unsafe asset destination')
   with tempfile.NamedTemporaryFile(dir=dst.parent,prefix='.asset-',delete=False) as stream:staged=Path(stream.name)
   try:
    shutil.copyfile(out/dst.name,staged);staged.chmod(0o644);os.replace(staged,dst)
   finally:staged.unlink(missing_ok=True)
 print('Detent: regenerated and verified',len(rs),'assets')
if __name__=='__main__':main()
