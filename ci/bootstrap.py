#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Pinned Linux x86-64 build tools. No credentials, no source edits."""
import argparse, hashlib, os, shutil, subprocess, tarfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOWNLOADS={
'node.tar.xz':('https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz','e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17'),
'build-tools.zip':('https://dl.google.com/android/repository/build-tools_r36_linux.zip','5d9ac77fb6ff43d9da518a337b4fcf8f9097113df531d99ccefe80ef7ce8250b'),
'platform.zip':('https://dl.google.com/android/repository/platform-36_r02.zip','37607369a28c5b640b3a7998868d45898ebcb777565a0e85f9acf36f29631d2e'),
'wff-validator.jar':('https://api.github.com/repos/google/watchface/releases/assets/933707599','b77b94956e1429ee06e814f21aa9d4a0411b270495cbeeaa6dcd87c8e9b2750d'),
'validator-push-cli-1.1.0-alpha01.jar':('https://dl.google.com/dl/android/maven2/com/google/android/wearable/watchface/validator/validator-push-cli/1.1.0-alpha01/validator-push-cli-1.1.0-alpha01.jar','04dc20a0994df3eaebf025e107f7589c147b2ce8a2c628745e01a5c0a63fe4dd'),
'memory-footprint.jar':('https://api.github.com/repos/google/watchface/releases/assets/933707593','877c49053ffa1ca610673464b8d35673df70dc2c406c5e867e3a4bb5540659a8'),
}
def digest(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def download(url, expected, out):
 if out.is_file() and digest(out)==expected:return
 tmp=out.with_suffix(out.suffix+'.part')
 try:
  cmd=['curl','-fsSL','--retry','3','--connect-timeout','20','--max-time','300']
  if 'api.github.com' in url:cmd+=['-H','Accept: application/octet-stream','-H','X-GitHub-Api-Version: 2022-11-28']
  subprocess.run(cmd+[url,'-o',str(tmp)],check=True)
  if digest(tmp)!=expected:raise ValueError(f'Digest mismatch: {out.name}; update pinned digest only after review.')
  tmp.replace(out)
 finally:tmp.unlink(missing_ok=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
 out.mkdir(parents=True,exist_ok=True);d=out/'downloads';d.mkdir(exist_ok=True)
 for name,(url,h) in DOWNLOADS.items():download(url,h,d/name)
 for name in ['node.tar.xz']:
  with tarfile.open(d/name) as t:t.extractall(out,filter='data')
 for name in ['build-tools.zip','platform.zip']:
  with zipfile.ZipFile(d/name) as z:
   for item in z.infolist():
    path=Path(item.filename)
    if path.is_absolute() or '..' in path.parts:raise ValueError('unsafe archive entry')
    z.extract(item,out)
    mode=(item.external_attr>>16)&0o777
    if mode and not item.is_dir():os.chmod(out/path,mode)
 for name in ['aapt2','zipalign','apksigner']:
  os.chmod(out/'android-16'/name,0o755)
 print('Pinned tools available:',out)
if __name__=='__main__':main()
