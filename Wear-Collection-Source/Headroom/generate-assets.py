#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Restore source-bound native glyph masks, authored geometry and one font."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parent
SOURCE_OUTPUTS=('res/raw/watchface.xml','res/values/strings.xml','source/editor-metadata.json','source/asset-geometry.json')
def verify(path,item):
    if not path.is_file():raise RuntimeError(f'Missing generated asset {path.name}')
    if 'rgba_sha256' in item:
        with Image.open(path) as im:
            im=im.convert('RGBA')
            if list(im.size)!=[item['width'],item['height']] or hashlib.sha256(im.tobytes()).hexdigest()!=item['rgba_sha256']:
                raise RuntimeError(f'Pixel drift: {path.name}')
    elif hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
        raise RuntimeError(f'Binary drift: {path.name}')
def generate(stage,font):
    draw=stage/'res/drawable-nodpi'
    draw.mkdir(parents=True)
    subprocess.run(['node',str(ROOT/'source/assets.cjs'),str(draw)],check=True)
    if (stage/'res/asset-geometry.json').read_bytes()!=(ROOT/'source/asset-geometry.json').read_bytes():
        raise RuntimeError('Authored geometry has changed')
    (stage/'res/asset-geometry.json').unlink()
    subprocess.run([sys.executable,str(ROOT/'source/make_fonts.py'),str(font),str(stage/'res/font')],check=True)
def manifest(stage):
    files=[]
    for path in sorted(stage.glob('res/**/*')):
        if not path.is_file():continue
        entry={'path':path.relative_to(stage).as_posix(),'original_bytes':path.stat().st_size}
        if path.suffix=='.png':
            with Image.open(path) as im:
                im=im.convert('RGBA')
                entry.update(width=im.width,height=im.height,rgba_sha256=hashlib.sha256(im.tobytes()).hexdigest())
        else:
            entry['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        files.append(entry)
    return {'schema':1,'files':files,'source_outputs':[{'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()}for p in SOURCE_OUTPUTS]}
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--verify-only',action='store_true')
    p.add_argument('--refresh-manifest',action='store_true')
    p.add_argument('--font',type=Path,default=ROOT.parent/'fonts/GoogleSansFlex.ttf')
    a=p.parse_args()
    m=ROOT/'generated-assets.json'
    if a.verify_only:
        for item in json.loads(m.read_text())['files']:verify(ROOT/item['path'],item)
        return
    with tempfile.TemporaryDirectory(prefix='headroom-assets-') as scratch:
        stage=Path(scratch);generate(stage,a.font)
        if a.refresh_manifest:m.write_text(json.dumps(manifest(stage),indent=2)+'\n')
        rows=json.loads(m.read_text())
        for record in rows['source_outputs']:verify(ROOT/record['path'],record)
        expected={record['path'] for record in rows['files']}
        built={p.relative_to(stage).as_posix() for p in stage.glob('res/**/*') if p.is_file()}
        if expected!=built:raise RuntimeError('Generated asset inventory changed')
        for record in rows['files']:verify(stage/record['path'],record)
        for record in rows['files']:
            target=ROOT/record['path'];target.parent.mkdir(parents=True,exist_ok=True)
            temp=target.with_suffix(target.suffix+'.tmp')
            temp.write_bytes((stage/record['path']).read_bytes());os.replace(temp,target)
        print(f"Headroom: {len(rows['files'])} source-bound generated assets verified")
if __name__=='__main__':main()
