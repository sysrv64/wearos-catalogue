#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Regenerate exact High Pass artwork and verify every source-bound digest."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,shutil,subprocess,sys,tempfile
from PIL import Image
ROOT=Path(__file__).resolve().parent
def load_manifest():
 manifest=json.loads((ROOT/'generated-assets.json').read_text())
 if manifest['schema']!=1 or not manifest['files']:raise ValueError('Invalid asset manifest')
 seen=set()
 for r in manifest['files']:
  p=PurePosixPath(r['path'])
  if p.is_absolute() or p.parts[:2]!=('res','drawable-nodpi') or len(p.parts)!=3 or not re.fullmatch(r'[a-z0-9_]+\.png',p.name) or p in seen:raise ValueError('Invalid asset path '+str(p))
  if not re.fullmatch(r'[a-f0-9]{64}',r['rgba_sha256']):raise ValueError('Invalid pixel digest')
  seen.add(p)
 if {x['path'] for x in manifest['source_outputs']}!={'res/raw/watchface.xml','source/bounds.json','source/samples.json','source/verity-contract.xml'}:raise ValueError('Invalid immutable source set')
 return manifest
def verify(root,manifest):
 expected={Path(x['path']).name for x in manifest['files']}
 actual={p.name for p in (root/'res/drawable-nodpi').glob('*.png')}
 if expected!=actual:raise ValueError('Asset list mismatch')
 for r in manifest['files']:
  p=root/r['path']
  if p.is_symlink() or not p.is_file():raise ValueError('Missing/unsafe '+str(p))
  with Image.open(p) as a:
   a=a.convert('RGBA')
   if a.size!=(r['width'],r['height']) or hashlib.sha256(a.tobytes()).hexdigest()!=r['rgba_sha256']:raise ValueError('Pixel mismatch '+str(p))
def verify_source(m):
 for x in m['source_outputs']:
  p=ROOT/x['path']
  if p.is_symlink() or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=x['sha256']:raise ValueError('Canonical source mismatch '+str(p))
def install(src,dst):
 if dst.is_symlink() or not dst.resolve().is_relative_to(ROOT):raise ValueError('Unsafe destination')
 dst.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=dst.parent,prefix='.asset-',delete=False) as f:
  staged=Path(f.name);f.write(src.read_bytes())
 try:staged.chmod(0o644);os.replace(staged,dst)
 finally:staged.unlink(missing_ok=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');a=p.parse_args()
 m=load_manifest();verify_source(m)
 if a.verify_only:verify(ROOT,m)
 else:
  with tempfile.TemporaryDirectory(prefix='highpass-') as tmp:
   stage=Path(tmp)
   subprocess.run([sys.executable,str(ROOT/'source/generate.py'),str(stage)],check=True)
   for name in ('bounds.json','samples.json'):
    if (stage/name).read_bytes()!=(ROOT/'source'/name).read_bytes():raise ValueError('Source-derived geometry changed: '+name)
   # Recompile WFF in the stage without mutating the immutable source.
   (stage/'source').mkdir();(stage/'res/raw').mkdir()
   shutil.copyfile(ROOT/'source/compile_wff.py',stage/'source/compile_wff.py')
   for name in ('bounds.json','samples.json'):shutil.copyfile(stage/name,stage/'source'/name)
   subprocess.run([sys.executable,str(stage/'source/compile_wff.py')],check=True)
   if (stage/'res/raw/watchface.xml').read_bytes()!=(ROOT/'res/raw/watchface.xml').read_bytes():raise ValueError('Canonical WFF out of sync')
   verify(stage,m)
   for r in m['files']:install(stage/r['path'],ROOT/r['path'])
   for f in (stage/'previews').glob('*.png'):install(f,ROOT/'previews'/f.name)
 print('High Pass: generated/verified',len(m['files']),'source-derived assets')
if __name__=='__main__':main()
