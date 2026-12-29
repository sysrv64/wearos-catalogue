#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Regenerate immutable source-derived Ink masks; verify every RGBA digest."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,subprocess,tempfile
from PIL import Image
root=Path(__file__).resolve().parent
def records():
 raw=json.loads((root/'generated-assets.json').read_text())
 if raw['schema']!=1 or not raw['files']:raise ValueError('Invalid asset manifest')
 seen=set()
 for r in raw['files']:
  p=PurePosixPath(r['path'])
  if p.is_absolute() or p.parts[:2]!=('res','drawable-nodpi') or len(p.parts)!=3 or not re.fullmatch(r'[a-z0-9_]+\.png',p.name) or p in seen:raise ValueError('Unsafe path: '+str(p))
  if not re.fullmatch(r'[a-f0-9]{64}',r['rgba_sha256']):raise ValueError('Invalid digest')
  seen.add(p)
 return raw['files']
def verify(p,r):
 if not p.is_file() or p.is_symlink():raise ValueError('Missing/unsafe '+str(p))
 with Image.open(p) as a:
  a=a.convert('RGBA')
  if a.size!=(r['width'],r['height']) or hashlib.sha256(a.tobytes()).hexdigest()!=r['rgba_sha256']:raise ValueError('Pixel mismatch '+str(p))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');args=p.parse_args()
 rs=records()
 if args.verify_only:
  for r in rs:verify(root/r['path'],r)
 else:
  with tempfile.TemporaryDirectory(prefix='ink-gen-') as tmp:
   stage=Path(tmp)
   subprocess.run([os.environ.get('NODE','node'),str(root/'source/concept/native-assets.cjs'),str(stage)],check=True)
   if (stage/"layout.json").read_bytes()!=(root/"source/layout.json").read_bytes():raise ValueError("Generated bounds changed")
   if {x.name for x in (stage/'res/drawable-nodpi').glob('*.png')}!={Path(r['path']).name for r in rs}:raise ValueError('Generated set changed')
   for r in rs:verify(stage/r['path'],r)
   for r in rs:
    dst=root/r['path'];dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.is_symlink() or not dst.resolve().is_relative_to(root):raise ValueError('Unsafe asset destination')
    with tempfile.NamedTemporaryFile(dir=dst.parent,prefix='.asset-',delete=False) as file:
     staged=Path(file.name);file.write((stage/r['path']).read_bytes())
    try:staged.chmod(0o644);os.replace(staged,dst)
    finally:staged.unlink(missing_ok=True)
 print('Ink: regenerated/verified',len(rs),'source-derived assets')
if __name__=='__main__':main()
