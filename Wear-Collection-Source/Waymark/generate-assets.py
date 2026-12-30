#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Regenerate exact source-bound fixed masks, preview and native font subsets."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys, tempfile
from PIL import Image

ROOT=Path(__file__).resolve().parent
def verify(path,record):
    if not path.is_file():raise RuntimeError(f"Missing generated asset: {path}")
    if 'rgba_sha256' in record:
        with Image.open(path) as im:
            im=im.convert('RGBA')
            if list(im.size)!=[record['width'],record['height']] or hashlib.sha256(im.tobytes()).hexdigest()!=record['rgba_sha256']:
                raise RuntimeError(f"Pixel drift: {path}")
    elif hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256']:
        raise RuntimeError(f"Font drift: {path}")
def generate(stage,font):
    subprocess.run(['node',str(ROOT/'source/concept/native-assets.cjs'),str(stage)],check=True)
    subprocess.run([sys.executable,str(ROOT/'source/derive_fonts.py'),str(font),str(stage/'res/font')],check=True)
def manifest(stage):
    out=[]
    for path in sorted(stage.glob('res/**/*')):
        if not path.is_file():continue
        row={'path':path.relative_to(stage).as_posix(),'original_bytes':path.stat().st_size}
        if path.suffix=='.png':
            with Image.open(path) as im:
                im=im.convert('RGBA')
                row.update(width=im.width,height=im.height,rgba_sha256=hashlib.sha256(im.tobytes()).hexdigest())
        else:row['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        out.append(row)
    return {'schema':1,'files':out,'source_outputs':[
        {'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()}
        for p in ('res/raw/watchface.xml','res/values/strings.xml','source/editor-metadata.json')]}
def main():
    p=argparse.ArgumentParser();p.add_argument('--verify-only',action='store_true')
    p.add_argument('--refresh-manifest',action='store_true');p.add_argument('--font',type=Path,default=ROOT.parent/'fonts/GoogleSansFlex.ttf')
    args=p.parse_args()
    m=ROOT/'generated-assets.json'
    if args.verify_only:
        for record in json.loads(m.read_text())['files']:verify(ROOT/record['path'],record)
        return
    with tempfile.TemporaryDirectory(prefix='waymark-generated-') as tmp:
        stage=Path(tmp);generate(stage,args.font)
        if args.refresh_manifest:m.write_text(json.dumps(manifest(stage),indent=2)+'\n')
        rows=json.loads(m.read_text())['files']
        for record in rows:verify(stage/record['path'],record)
        for record in rows:
            dest=ROOT/record['path'];dest.parent.mkdir(parents=True,exist_ok=True)
            tmp=dest.with_suffix(dest.suffix+'.tmp')
            tmp.write_bytes((stage/record['path']).read_bytes());os.replace(tmp,dest)
        print(f"Waymark: {len(rows)} fixed masks, preview and native fonts verified")
if __name__=='__main__':main()
