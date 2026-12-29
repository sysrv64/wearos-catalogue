#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Regenerate Raster's source-derived sprites; verify every uncompressed RGBA hash first."""
from pathlib import Path,PurePosixPath
from PIL import Image
import argparse,hashlib,json,os,re,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parent
MANIFEST=ROOT/'generated-assets.json'
def records():
    d=json.loads(MANIFEST.read_text());assert d['schema']==1
    rs=d['files'];seen=set()
    for r in rs:
        p=PurePosixPath(r['path'])
        if p.is_absolute() or '..' in p.parts or p.parts[:2]!=('res','drawable-nodpi') or len(p.parts)!=3 or not re.fullmatch(r'[a-z0-9_]+\.png',p.name) or p in seen:raise ValueError('Unsafe asset path '+str(p))
        if not re.fullmatch(r'[a-f0-9]{64}',r['rgba_sha256']):raise ValueError('Bad digest')
        seen.add(p)
    return rs
def verify(path,r):
    if not path.is_file() or path.is_symlink():raise ValueError('Missing/unsafe asset '+str(path))
    with Image.open(path) as im:
        rgba=im.convert('RGBA')
        if rgba.size!=(r['width'],r['height']) or hashlib.sha256(rgba.tobytes()).hexdigest()!=r['rgba_sha256']:raise RuntimeError('RGBA or dimensions changed '+str(path))
def main():
    p=argparse.ArgumentParser();p.add_argument('--verify-only',action='store_true');a=p.parse_args()
    rs=records()
    if a.verify_only:
        for r in rs:verify(ROOT/r['path'],r)
    else:
        with tempfile.TemporaryDirectory(prefix='raster-gen-') as d:
            out=Path(d)
            subprocess.run([sys.executable,str(ROOT/'source/render.py'),str(out)],check=True)
            if {p.name for p in out.glob('*.png')}!={Path(r['path']).name for r in rs}:raise RuntimeError('Generated set changed')
            for r in rs:verify(out/Path(r['path']).name,r)
            for r in rs:
                dst=ROOT/r['path'];dst.parent.mkdir(parents=True,exist_ok=True)
                if dst.is_symlink() or not dst.resolve().is_relative_to(ROOT):raise RuntimeError('Unsafe asset destination')
                with tempfile.NamedTemporaryFile(dir=dst.parent,prefix='.asset-',delete=False) as f:
                    staged=Path(f.name);f.write((out/dst.name).read_bytes())
                try:staged.chmod(0o644);os.replace(staged,dst)
                finally:staged.unlink(missing_ok=True)
    print('Raster: verified',len(rs),'source-derived assets')
if __name__=='__main__':main()
