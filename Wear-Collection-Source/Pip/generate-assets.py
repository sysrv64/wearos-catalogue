#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rebuild Pip's source-derived assets in a disposable stage, verifying RGBA digests."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,subprocess,tempfile,sys
from PIL import Image
R=Path(__file__).resolve().parent
M=R/'generated-assets.json'
def manifest():
 data=json.loads(M.read_text()); records=data['files']
 if data['schema']!=1 or not records:raise ValueError('Invalid asset manifest')
 paths=set()
 for record in records:
  p=PurePosixPath(record['path'])
  if p.is_absolute() or p.parts[:2]!=('res','drawable-nodpi') or len(p.parts)!=3 or not re.fullmatch(r'[a-z0-9_]+\.png',p.name) or p in paths:raise ValueError('Unsafe manifest path: '+str(p))
  if not re.fullmatch(r'[0-9a-f]{64}',record['rgba_sha256']):raise ValueError('Invalid digest')
  paths.add(p)
 return records
def verify(root,records):
 for record in records:
  p=root/record['path']
  if not p.is_file() or p.is_symlink():raise ValueError('Missing/unsafe '+str(p))
  with Image.open(p) as i:
   rgba=i.convert('RGBA')
   if rgba.size!=(record['width'],record['height']) or hashlib.sha256(rgba.tobytes()).hexdigest()!=record['rgba_sha256']:raise ValueError('Pixel mismatch '+str(p))
def replace(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.is_symlink() or not dst.resolve().is_relative_to(R):raise ValueError('Unsafe destination '+str(dst))
 with tempfile.NamedTemporaryFile(dir=dst.parent,prefix='.asset-',delete=False) as tmp:
  stage=Path(tmp.name);tmp.write(src.read_bytes())
 try:stage.chmod(0o644);os.replace(stage,dst)
 finally:stage.unlink(missing_ok=True)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--verify-only',action='store_true');args=ap.parse_args()
 rs=manifest()
 if args.verify_only:verify(R,rs);print('Pip: verified',len(rs),'asset digests');return
 with tempfile.TemporaryDirectory(prefix='pip-assets-') as td:
  stage=Path(td)
  subprocess.run([os.environ.get('NODE','node'),str(R/'source/concept/native-assets.cjs'),str(stage)],check=True)
  subprocess.run([sys.executable,str(R/'source/compile_wff.py'),'--output',str(stage/'watchface.xml')],check=True)
  if (stage/'watchface.xml').read_bytes()!=(R/'res/raw/watchface.xml').read_bytes():raise ValueError('Canonical WFF source out of sync')
  expected={Path(x['path']).name for x in rs}
  if {p.name for p in (stage/'res/drawable-nodpi').glob('*.png')}!=expected:raise ValueError('Generated asset inventory differs')
  verify(stage,rs)
  for r in rs:replace(stage/r['path'],R/r['path'])
  for preview in (stage/'previews').glob('*.png'):replace(preview,R/'previews'/preview.name)
 print('Pip: regenerated/verified',len(rs),'source-derived assets')
if __name__=='__main__':main()
