#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rebuild the separately clocked Runway road, numeral masks and native-layer preview."""
from pathlib import Path,PurePosixPath
from PIL import Image
import argparse,hashlib,json,os,subprocess,tempfile
ROOT=Path(__file__).resolve().parent
MANIFEST=ROOT/'generated-assets.json'
def record(p,base):
    with Image.open(p) as im:
        im=im.convert('RGBA')
        return {'path':p.relative_to(base).as_posix(),'width':im.width,'height':im.height,'rgba_sha256':hashlib.sha256(im.tobytes()).hexdigest()}
def inventory(base):return [record(p,base) for p in sorted((base/'res/drawable-nodpi').glob('*.png'))]
def verify_manifest(records):
    seen=set()
    for row in records:
        p=PurePosixPath(row['path'])
        if p in seen or p.parts[:2]!=('res','drawable-nodpi') or len(p.parts)!=3 or p.suffix!='.png' or p.is_absolute():raise ValueError('Unsafe asset path '+str(p))
        seen.add(p)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify-only',action='store_true');p.add_argument('--refresh-approved-manifest',action='store_true');p.add_argument('--proof-dir',type=Path);a=p.parse_args()
    if a.verify_only:
        manifest=json.loads(MANIFEST.read_text());approved=manifest['files'];verify_manifest(approved)
        for row in manifest.get('source_outputs',[]):
            if hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('Generated source bound mismatch')
        if approved!=inventory(ROOT):raise RuntimeError('Asset manifest mismatch')
        print('Runway: verified',len(approved),'assets');return
    with tempfile.TemporaryDirectory(prefix='runway-assets-') as tmp:
        stage=Path(tmp);subprocess.run([os.environ.get('NODE','node'),str(ROOT/'source/concept/native-assets.cjs'),str(stage)],check=True)
        records=inventory(stage);verify_manifest(records)
        bounds='source/road-bounds.json'
        actual_bounds=(stage/bounds).read_bytes()
        if actual_bounds!=(ROOT/bounds).read_bytes():
            raise RuntimeError('Generated ribbon bounds changed; rebind source explicitly before regenerating XML')
        summary={'schema':1,'face':'Runway','entrypoint':'generate-assets.py','source_outputs':[{'path':bounds,'sha256':hashlib.sha256(actual_bounds).hexdigest()}],'files':records}
        if a.refresh_approved_manifest:
            MANIFEST.write_text(json.dumps(summary,indent=2)+'\n')
        elif summary!=json.loads(MANIFEST.read_text()):raise RuntimeError('Generated output differs from approved pixel hashes or source bounds')
        for row in records:
            t=ROOT/row['path'];t.parent.mkdir(exist_ok=True,parents=True)
            if t.is_symlink() or not t.resolve().is_relative_to(ROOT):raise ValueError('Unsafe destination '+str(t))
            with tempfile.NamedTemporaryFile(dir=t.parent,prefix='.asset-',delete=False) as f:
                staged=Path(f.name);f.write((stage/row['path']).read_bytes())
            try:staged.chmod(0o644);os.replace(staged,t)
            finally:staged.unlink(missing_ok=True)
        if a.proof_dir:
            a.proof_dir.mkdir(parents=True,exist_ok=True)
            for file in (stage/'previews').glob('*.png'):(a.proof_dir/file.name).write_bytes(file.read_bytes())
        print('Runway: generated and verified',len(records),'source-derived assets')
if __name__=='__main__':main()
