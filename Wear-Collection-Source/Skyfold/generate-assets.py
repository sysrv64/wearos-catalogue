#!/usr/bin/env python3
"""Deterministically rebuild this face, with no checked-in generated binaries."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
MANIFEST=json.loads((ROOT/'generated-assets.json').read_text())
CLOUD_HASH='ba422a978624ec0c34b9d42b3fef263ddfcca69d42e09e1f1ebcd90deafff3cf'
def verify(path,record):
 if not path.is_file():raise RuntimeError('Missing '+record['path'])
 if path.suffix=='.png':
  with Image.open(path) as image:
   rgba=image.convert('RGBA');actual=hashlib.sha256(rgba.tobytes()).hexdigest()
   if rgba.size!=(record['width'],record['height']) or actual!=record['rgba_sha256']:raise RuntimeError('RGBA hash/dimensions changed: '+record['path'])
 elif hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256']:raise RuntimeError('Binary hash changed: '+record['path'])
def run(*args,**kwargs):subprocess.run([str(a) for a in args],check=True,**kwargs)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');a=p.parse_args()
 if a.verify_only:
  for r in MANIFEST['files']:verify(ROOT/r['path'],r)
  print(f'{ROOT.name}: verified {len(MANIFEST["files"])} assets');return
 deps=ROOT/'source/concept/node_modules'
 if not (deps/'@napi-rs/canvas').is_dir():raise RuntimeError('Install pinned build dependency: npm ci --prefix source/concept --no-audit --no-fund')
 with tempfile.TemporaryDirectory(prefix='skyfold-assets-') as t:
  stage=Path(t)/'Skyfold'
  for d in ['res/drawable-nodpi','res/font','previews']:(stage/d).mkdir(parents=True)
  shutil.copytree(ROOT/'source',stage/'source',ignore=shutil.ignore_patterns('__pycache__','*.pyc','node_modules','cloud.png'))
  concept=stage/'source/concept'
  os.symlink(deps.resolve(),concept/'node_modules',target_is_directory=True)
  run('g++','-std=c++17','-O3','-fopenmp',concept/'vapor.cpp','-o',stage/'vapor')
  rgba=subprocess.check_output([str(stage/'vapor'),'5'],env=dict(os.environ,OMP_NUM_THREADS='4'))
  if len(rgba)!=900*480*4 or hashlib.sha256(rgba).hexdigest()!=CLOUD_HASH:raise RuntimeError('Procedural cloud no longer matches the approved volume')
  Image.frombytes('RGBA',(900,480),rgba).save(concept/'cloud.png')
  run(sys.executable,stage/'source/fonts.py',stage,env=dict(os.environ,SOURCE_DATE_EPOCH='1798440940'))
  run('node',stage/'source/extract_layers.cjs',stage)
  for r in MANIFEST['files']:verify(stage/r['path'],r)
  for r in MANIFEST['files']:
   dst=ROOT/r['path'];dst.parent.mkdir(parents=True,exist_ok=True)
   tmp=dst.with_name(dst.name+'.generated.tmp');shutil.copyfile(stage/r['path'],tmp);os.replace(tmp,dst)
 print(f'{ROOT.name}: regenerated and verified {len(MANIFEST["files"])} assets')
if __name__=='__main__':main()
