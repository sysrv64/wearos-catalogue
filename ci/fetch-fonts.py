#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Materialize pinned licensed upstream fonts; never publish keys or remove notices."""
import argparse, json, subprocess, sys, shutil, tempfile, os, re, zipfile
from pathlib import Path
from bootstrap import digest, download
ROOT=Path(__file__).resolve().parents[1]
def relpath(root,name):
 p=Path(name)
 if p.is_absolute() or '..' in p.parts or not (root/p).resolve().is_relative_to(root):raise ValueError('Unsafe font path: '+name)
 return root/p
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--cache',type=Path,required=True);p.add_argument('--clean-required',action='store_true');a=p.parse_args()
 root=a.source.resolve();cache=a.cache.resolve();cache.mkdir(parents=True,exist_ok=True)
 lock=json.loads((root/'fonts.lock.json').read_text());assert lock['schema']==1
 outputs=[]
 for entry in lock['downloads']:
  sha=entry['sha256'];assert re.fullmatch('[0-9a-f]{64}',sha)
  path=cache/(sha+'.ttf')
  if 'archive_sha256' in entry:
   archive_sha=entry['archive_sha256'];assert re.fullmatch('[0-9a-f]{64}',archive_sha)
   archive=cache/(archive_sha+'.zip');download(entry['url'],archive_sha,archive)
   if not path.is_file() or digest(path)!=sha:
    with zipfile.ZipFile(archive) as z:
     member=z.getinfo(entry['member']);assert 0<member.file_size<32*1024*1024
     data=z.read(member)
    temp=path.with_suffix('.part')
    try:
     temp.write_bytes(data)
     if digest(temp)!=sha:raise ValueError('Archived font checksum mismatch')
     os.replace(temp,path)
    finally:temp.unlink(missing_ok=True)
  else:download(entry['url'],sha,path)
  for name in entry['destinations']:
   output=relpath(root,name)
   if output.exists():
    if a.clean_required or digest(output)!=sha:raise ValueError('Unexpected existing font '+name)
   else:
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent,delete=False) as f:temp=Path(f.name)
    try:
     shutil.copyfile(path,temp);temp.chmod(0o644)
     if digest(temp)!=sha:raise ValueError('Font checksum mismatch: '+name)
     os.replace(temp,output)
    finally:temp.unlink(missing_ok=True)
   outputs.append((output,sha))
 for d in lock['derived']:
  script=relpath(root,d['script'])
  for x in d['outputs']:
   output=relpath(root,x['path'])
   if a.clean_required and output.exists():raise ValueError('Unexpected existing derived font '+x['path'])
  subprocess.run([sys.executable,str(script),*[str(relpath(root,x)) for x in d.get("args",[])]],cwd=root,check=True)
  for x in d['outputs']:outputs.append((relpath(root,x['path']),x['sha256']))
 for output,sha in outputs:
  if not output.is_file() or digest(output)!=sha:raise ValueError('Font checksum mismatch: '+str(output.relative_to(root)))
 print('Verified',len(outputs),'fetched/derived font files')
if __name__=='__main__':main()
