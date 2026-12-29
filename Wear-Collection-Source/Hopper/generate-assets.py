#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministically build individual Hopper assets from its original C++ simulation and Canvas masks."""
import argparse,hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
manifest_path=root/'generated-assets.json'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def pixelrec(path,prefix):
 with Image.open(path) as a:
  a=a.convert('RGBA')
  return {'path':str(path.relative_to(prefix)),'width':a.width,'height':a.height,'rgba_sha256':hashlib.sha256(a.tobytes()).hexdigest()}
def run():
 p=argparse.ArgumentParser();p.add_argument('--verify-only',action='store_true');p.add_argument('--record',action='store_true');a=p.parse_args()
 if a.verify_only:
  manifest=json.loads(manifest_path.read_text())
  for rec in manifest['files']:
   if pixelrec(root/rec['path'],root)!=rec:raise SystemExit('Hopper pixel hash mismatch: '+rec['path'])
  for rec in manifest['source_outputs']:
   if sha(root/rec['path'])!=rec['sha256']:raise SystemExit('Hopper generated source mismatch: '+rec['path'])
  return
 with tempfile.TemporaryDirectory(prefix='hopper-') as work:
  work=Path(work);stage=work/'out';stage.mkdir()
  for d in ['res/raw','source']: (stage/d).mkdir(parents=True)
  subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O3',str(root/'source/concept/motion.cpp'),'-o',str(work/'simulate')],check=True)
  with open(work/'motion.bin','wb') as f:subprocess.run([str(work/'simulate')],stdout=f,check=True)
  if (work/'motion.bin').stat().st_size!=691200:raise SystemExit('Hopper invalid motion data size')
  if sha(work/'motion.bin')!='22431349b54416e0a176bfa59ee29ae4838d0fe0261cfba5f1d02f99863b43f7':raise SystemExit('Hopper C++ simulation differs from original source cache; review compiler/platform before publishing')
  subprocess.run(['python3',str(root/'source/generate.py'),str(work/'motion.bin'),'--output',str(stage/'res/raw/watchface.xml'),'--contract',str(stage/'source/verity-contract.xml')],check=True)
  subprocess.run(['node',str(root/'source/concept/native-assets.cjs'),str(stage),str(work/'motion.bin')],check=True)
  files=[pixelrec(f,stage) for f in sorted((stage/'res').rglob('*.png'))]
  source_outputs=[{'path':str(f.relative_to(stage)),'sha256':sha(f)} for f in [stage/'res/raw/watchface.xml',stage/'source/verity-contract.xml']]
  manifest={'schema':1,'files':files,'source_outputs':source_outputs}
  if a.record:manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
  elif json.loads(manifest_path.read_text())!=manifest:raise SystemExit('Hopper generated output differs from pinned manifest; inspect before recording')
  for f in (stage/"previews").glob("*.png"):
   dst=root/"previews"/f.name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
  for rec in files+source_outputs:
   dst=root/rec['path'];dst.parent.mkdir(parents=True,exist_ok=True);tmp=dst.with_name(dst.name+'.generated.tmp');shutil.copyfile(stage/rec['path'],tmp);os.replace(tmp,dst)
 print(f'Hopper: {len(files)} verified masks and preview; source simulation compiled')
if __name__=='__main__':run()
