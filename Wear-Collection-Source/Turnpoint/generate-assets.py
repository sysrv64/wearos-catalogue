#!/usr/bin/env python3
"""Rebuild one face's exact assets; never use existing generated PNG/TTF as input."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
MANIFEST=json.loads((ROOT/'generated-assets.json').read_text())
def verify(path,record):
 if not path.is_file():raise RuntimeError('Missing '+record['path'])
 if path.suffix=='.png':
  with Image.open(path) as image:
   rgba=image.convert('RGBA');actual=hashlib.sha256(rgba.tobytes()).hexdigest()
   if rgba.size!=(record['width'],record['height']) or actual!=record['rgba_sha256']:
    raise RuntimeError(f'RGBA hash/dimensions changed: {record["path"]} ({rgba.size}, {actual})')
 elif hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256']:
  raise RuntimeError('Binary hash changed: '+record['path'])
def execute(*args,**kwargs):subprocess.run([str(a) for a in args],check=True,**kwargs)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');a=p.parse_args()
 if a.verify_only:
  for r in MANIFEST['files']:verify(ROOT/r['path'],r)
  print(f'{ROOT.name}: verified {len(MANIFEST["files"])} assets');return
 with tempfile.TemporaryDirectory(prefix='turnpoint-assets-') as t:
  stage=Path(t)/'Turnpoint'
  for d in ['res/drawable-nodpi','res/font','previews']:(stage/d).mkdir(parents=True)
  shutil.copytree(ROOT/'source',stage/'source',ignore=shutil.ignore_patterns('__pycache__','*.pyc','node_modules'))
  execute(sys.executable,stage/'source/fonts.py',stage,env=dict(os.environ,SOURCE_DATE_EPOCH='1798440940'))
  execute(sys.executable,stage/'source/numeric_glyphs.py',stage)
  execute('node',stage/'source/extract_layers.cjs',stage)
  execute('node',stage/'source/preview.cjs',stage,'--picker-only')
  shutil.copyfile(stage/'previews/active.png',stage/'res/drawable-nodpi/preview.png')
  for r in MANIFEST['files']:verify(stage/r['path'],r)
  for r in MANIFEST['files']:
   dst=ROOT/r['path'];dst.parent.mkdir(parents=True,exist_ok=True)
   tmp=dst.with_name(dst.name+'.generated.tmp');shutil.copyfile(stage/r['path'],tmp);os.replace(tmp,dst)
 print(f'{ROOT.name}: regenerated and verified {len(MANIFEST["files"])} assets')
if __name__=='__main__':main()
