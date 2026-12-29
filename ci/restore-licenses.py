#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Restore original license paths only in an authorized build copy."""
import argparse, hashlib, json, os, shutil, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def safe(root,rel):
 p=Path(rel)
 if p.is_absolute() or '..' in p.parts or not (root/p).resolve().is_relative_to(root):raise ValueError('unsafe license path '+rel)
 return root/p
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--clean-required',action='store_true');a=p.parse_args()
 dest=a.source.resolve();central=ROOT/'Licenses';lock=json.loads((central/'index.json').read_text());assert lock['schema']==1
 n=0
 for entry in lock['entries']:
  origin=safe(central,entry['archive']);expected=entry['sha256']
  if sha(origin)!=expected:raise ValueError('License integrity mismatch '+str(origin))
  if entry['project']!='Wear-Collection-Source':continue
  target=safe(dest,entry['path'])
  if target.exists():
   if a.clean_required or sha(target)!=expected:raise ValueError('Existing license mismatch '+str(target))
  else:
   target.parent.mkdir(parents=True,exist_ok=True)
   with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as stream:tmp=Path(stream.name)
   try:
    shutil.copyfile(origin,tmp);tmp.chmod(0o644);os.replace(tmp,target)
   finally:tmp.unlink(missing_ok=True)
  n+=1
 # Embed GPL terms and preserved attribution in each resource-only APK.
 catalog=json.loads((dest/'catalog.json').read_text())['faces']
 for face in catalog:
  folder=safe(dest,str(Path(face['metadata']).parent))
  legal=folder/'assets/licenses'
  legal.mkdir(parents=True,exist_ok=True)
  for name in ('GPL-3.0.txt','WATCH-FACES-NOTICE.txt'):
   shutil.copyfile(central/name,legal/name)
  for entry in lock['entries']:
   if entry['project']!='Wear-Collection-Source':continue
   path=Path(entry['path'])
   # Face-specific attribution plus the original collection/shared notices.
   if path.parts[0]!=folder.name and path.parts[0] not in ('licenses','shared','tools') and entry['path']!='NOTICE.txt':continue
   target=safe(legal,'third-party/'+entry['path'])
   target.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(safe(central,entry['archive']),target)
 print('Restored',n,'original face/collection license and notice files; GPL terms staged for',len(catalog),'APKs')
if __name__=='__main__':main()
