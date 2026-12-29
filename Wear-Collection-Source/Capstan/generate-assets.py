#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Capstan clean deterministic face-local generator; no binary source assets."""
import argparse,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
manifest=json.loads((root/'generated-assets.json').read_text())['files']
def verify(path,rec):
 with Image.open(path) as a:
  a=a.convert('RGBA')
  if a.size!=(rec['width'],rec['height']) or hashlib.sha256(a.tobytes()).hexdigest()!=rec['rgba_sha256']:raise RuntimeError('Pixel hash mismatch: '+str(path))
def main():
 p=argparse.ArgumentParser();p.add_argument('--verify-only',action='store_true');a=p.parse_args()
 if a.verify_only:
  for rec in manifest:verify(root/rec['path'],rec)
 else:
  with tempfile.TemporaryDirectory(prefix='capstan-generated-') as t:
   stage=Path(t)
   subprocess.run(['node',str(root/'source/concept/native-assets.cjs'),str(stage)],check=True)
   for rec in manifest:verify(stage/rec['path'],rec)
   for rec in manifest:
    target=root/rec['path'];target.parent.mkdir(parents=True,exist_ok=True)
    tmp=target.with_name(target.name+'.generated.tmp');tmp.write_bytes((stage/rec['path']).read_bytes());os.replace(tmp,target)
 print(f'Capstan: {len(manifest)} verified generated masks/preview')
if __name__=='__main__':main()
