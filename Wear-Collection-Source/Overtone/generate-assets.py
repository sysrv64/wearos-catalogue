#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rebuild Overtone source-generated assets, verify exact RGBA and commit atomically."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,shutil,subprocess,sys,tempfile
from PIL import Image
ROOT=Path(__file__).resolve().parent
def records():
    data=json.loads((ROOT/'generated-assets.json').read_text())
    if data.get('schema')!=1 or not data.get('files'): raise ValueError('Invalid manifest')
    seen=set()
    for r in data['files']:
        p=PurePosixPath(r['path'])
        if len(p.parts)!=3 or p.parts[:2]!=('res','drawable-nodpi') or not re.fullmatch(r'[a-z0-9_]+\.png',p.name) or p in seen:raise ValueError('Unsafe or duplicate resource path: '+str(p))
        if not re.fullmatch(r'[a-f0-9]{64}',r['rgba_sha256']):raise ValueError('Invalid digest')
        seen.add(p)
    return data['files']
def verify(path,r):
    if not path.is_file() or path.is_symlink():raise ValueError('Missing/unsafe asset '+str(path))
    with Image.open(path) as im:
        rgba=im.convert('RGBA')
        digest=hashlib.sha256(rgba.tobytes()).hexdigest()
        if rgba.size!=(r['width'],r['height']) or digest!=r['rgba_sha256']:raise ValueError(f'Generated pixels changed: {r["path"]} {digest}')
def generate(stage):
    # Exact pinned npm version and package integrity. Never install dependencies into source tree.
    deps=stage/'deps';deps.mkdir()
    for name in ('package.json','package-lock.json'):shutil.copyfile(ROOT/'source/concept'/name,deps/name)
    subprocess.run(['npm','ci','--ignore-scripts','--omit=dev','--no-audit','--no-fund','--cache',str(stage/'npm-cache')],cwd=deps,check=True,timeout=300)
    env=dict(os.environ,NODE_PATH=str(deps/'node_modules'))
    out=stage/'assets'
    subprocess.run(['node',str(ROOT/'source/assets.cjs'),str(out)],env=env,check=True,timeout=1200)
    # Atlas is entirely opaque; remove redundant alpha encoding, preserving every RGB value.
    for p in out.glob('wave_*.png'):
        with Image.open(p) as source:
            if source.getchannel('A').getextrema()!=(255,255):raise ValueError('Nonopaque wave frame')
            im=source.convert('RGB')
        im.save(p,compress_level=6)
    return out
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--verify-only',action='store_true');a=ap.parse_args()
    rs=records()
    if a.verify_only:
        for r in rs:verify(ROOT/r['path'],r)
        print('Overtone verified',len(rs),'assets');return
    with tempfile.TemporaryDirectory(prefix='overtone-source-') as temp:
        stage=Path(temp);out=generate(stage)
        if {p.name for p in out.glob('*.png')}!={Path(r['path']).name for r in rs}:raise ValueError('Generated asset set changed')
        for r in rs:verify(out/Path(r['path']).name,r)
        for r in rs:
            dest=ROOT/r['path'];dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.is_symlink() or not dest.resolve().is_relative_to(ROOT):raise ValueError('Unsafe destination')
            with tempfile.NamedTemporaryFile(dir=dest.parent,prefix='.asset-',delete=False) as f:staged=Path(f.name)
            try:
                shutil.copyfile(out/dest.name,staged);staged.chmod(0o644);os.replace(staged,dest)
            finally:staged.unlink(missing_ok=True)
    print('Overtone regenerated and verified',len(rs),'assets')
if __name__=='__main__':main()
