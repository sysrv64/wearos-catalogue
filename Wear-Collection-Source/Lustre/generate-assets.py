#!/usr/bin/env python3
"""Build and verify the exact authoring assets in a disposable stage."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
M=R/'generated-assets.json'
def record(path,root):
    with Image.open(path) as image:
        rgba=image.convert('RGBA')
        return dict(path=str(path.relative_to(root)),width=rgba.width,height=rgba.height,rgba_sha256=hashlib.sha256(rgba.tobytes()).hexdigest(),original_bytes=path.stat().st_size)
def verify(root,manifest):
    for r in manifest['files']:
        p=root/r['path'];actual=record(p,root)
        if any(actual[k]!=r[k] for k in ('width','height','rgba_sha256')):raise RuntimeError('Asset mismatch: '+r['path'])
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--verify-only',action='store_true');a=ap.parse_args()
    manifest=json.loads(M.read_text())
    if a.verify_only:verify(R,manifest);print('Lustre: verified',len(manifest['files']),'assets');return
    with tempfile.TemporaryDirectory(prefix='lustre-') as td:
        stage=Path(td)
        shutil.copytree(R/'source',stage/'source',ignore=shutil.ignore_patterns('__pycache__','*.pyc','node_modules'))
        (stage/'res/raw').mkdir(parents=True)
        subprocess.run([sys.executable,stage/'source/generate.py'],check=True)
        subprocess.run([sys.executable,stage/'source/compile_wff.py'],check=True)
        if (stage/'res/raw/watchface.xml').read_bytes()!=(R/'res/raw/watchface.xml').read_bytes():raise RuntimeError('Canonical WFF source out of sync')
        verify(stage,manifest)
        for r in manifest['files']:
            p=R/r['path'];p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.generated.tmp')
            shutil.copyfile(stage/r['path'],tmp);os.replace(tmp,p)
        for p in (stage/'previews').glob('*.png'):
            dst=R/'previews'/p.name;dst.parent.mkdir(exist_ok=True);shutil.copyfile(p,dst)
    print('Lustre: generated and verified',len(manifest['files']),'assets')
if __name__=='__main__':main()
