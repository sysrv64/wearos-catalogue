#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate source-derived native assets in a disposable stage and prove hashes."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
M=R/'generated-assets.json'
def record(path,root):
    with Image.open(path) as im:
        im=im.convert('RGBA')
        return dict(path=str(path.relative_to(root)),width=im.width,height=im.height,rgba_sha256=hashlib.sha256(im.tobytes()).hexdigest(),original_bytes=path.stat().st_size)
def verify(root,manifest):
    for item in manifest['files']:
        p=root/item['path']
        if p.is_symlink() or not p.resolve().is_relative_to(root):raise RuntimeError('Unsafe asset path '+str(p))
        actual=record(p,root)
        if any(actual[k]!=item[k] for k in ('width','height','rgba_sha256')):raise RuntimeError('Asset mismatch: '+item['path'])
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--verify-only',action='store_true');a=ap.parse_args()
    m=json.loads(M.read_text())
    if a.verify_only:verify(R,m);print('Verge: verified',len(m['files']),'assets');return
    with tempfile.TemporaryDirectory(prefix='verge-gen-') as td:
        stage=Path(td)
        (stage/'res/raw').mkdir(parents=True)
        (stage/'source').mkdir()
        subprocess.run([os.environ.get('NODE','node'),str(R/'source/native-assets.cjs'),str(stage)],check=True)
        subprocess.run([sys.executable,str(R/'source/compile_wff.py'),str(stage)],check=True)
        for name in ('res/raw/watchface.xml','source/verity-contract.xml'):
            if (stage/name).read_bytes()!=(R/name).read_bytes():raise RuntimeError('Canonical source out of sync: '+name)
        verify(stage,m)
        for item in m['files']:
            p=R/item['path'];p.parent.mkdir(parents=True,exist_ok=True)
            if p.is_symlink() or not p.resolve().is_relative_to(R):raise RuntimeError('Unsafe asset destination '+str(p))
            with tempfile.NamedTemporaryFile(dir=p.parent,prefix='.asset-',delete=False) as f:
                t=Path(f.name);f.write((stage/item['path']).read_bytes())
            try:t.chmod(0o644);os.replace(t,p)
            finally:t.unlink(missing_ok=True)
        for p in (stage/'previews').glob('*.png'):
            dst=R/'previews'/p.name;dst.parent.mkdir(exist_ok=True);shutil.copyfile(p,dst)
    print('Verge: generated and verified',len(m['files']),'assets')
if __name__=='__main__':main()
