#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reproducibly rebuild Poise's derivative font, native scene and previews."""
import argparse,hashlib,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
MANIFEST=ROOT/'generated-assets.json'
CONCEPT=ROOT/'source/concept'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(base,path):
    p=base/path
    if p.suffix=='.png':
        with Image.open(p) as im:
            return {'path':str(path),'width':im.width,'height':im.height,'rgba_sha256':hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest()}
    return {'path':str(path),'sha256':sha(p)}
def check_path(p):
    if p.is_absolute() or '..' in p.parts or not re.fullmatch(r'(res/(drawable-nodpi/preview\.png|font/poise_drawn\.ttf|raw/watchface\.xml)|source/verity-contract\.xml)',str(p)):
        raise RuntimeError('Unsafe generated destination: '+str(p))
    d=ROOT/p
    if d.is_symlink() or not d.resolve().is_relative_to(ROOT):raise RuntimeError('Unsafe generated destination')
def verify_manifest(m,base):
    if m.get('schema')!=1 or not m.get('files'):raise RuntimeError('Invalid asset manifest')
    seen=set()
    for row in m['files']+m['source_outputs']:
        p=Path(row['path']);check_path(p)
        if p in seen:raise RuntimeError('Duplicate generated path')
        seen.add(p)
        if record(base,p)!=row:raise RuntimeError('Generated digest mismatch: '+str(p))
def run():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record',action='store_true',help='Update the manifest for an intentional source revision')
    p.add_argument('--verify-only',action='store_true');a=p.parse_args()
    if a.verify_only:
        verify_manifest(json.loads(MANIFEST.read_text()),ROOT);print('Poise: verified generated digests');return
    with tempfile.TemporaryDirectory(prefix='poise-gen-') as td:
        t=Path(td);stage=t/'build';src=stage/'source';src.mkdir(parents=True)
        node=os.environ.get('NODE','node')
        paths=t/'glyphs.json'
        subprocess.run([node,str(CONCEPT/'native-paths.cjs'),str(paths)],check=True)
        subprocess.run([sys.executable,str(ROOT/'source/make_font.py'),str(paths),str(stage/'res/font/poise_drawn.ttf')],check=True)
        subprocess.run([sys.executable,str(ROOT/'source/generate.py'),str(stage/'res/raw/watchface.xml')],check=True)
        subprocess.run([node,str(CONCEPT/'contract-fixtures.cjs'),str(src/'verity-contract.xml')],check=True)
        subprocess.run([node,str(CONCEPT/'native-assets.cjs'),str(stage)],check=True)
        files=[record(stage,Path(x)) for x in ('res/drawable-nodpi/preview.png','res/font/poise_drawn.ttf')]
        outputs=[record(stage,Path(x)) for x in ('res/raw/watchface.xml','source/verity-contract.xml')]
        m={'schema':1,'face':'Poise','entrypoint':'generate-assets.py','files':files,'source_outputs':outputs}
        if a.record:MANIFEST.write_text(json.dumps(m,indent=2)+'\n')
        elif json.loads(MANIFEST.read_text())!=m:raise RuntimeError('Generated resources changed; inspect before recording')
        verify_manifest(m,stage)
        for row in files+outputs:
            dst=ROOT/row['path'];dst.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dst.parent,prefix='.poise-',delete=False) as f:
                tmp=Path(f.name);f.write((stage/row['path']).read_bytes())
            try:tmp.chmod(0o644);os.replace(tmp,dst)
            finally:tmp.unlink(missing_ok=True)
        for f in (stage/'previews').glob('*.png'):
            dst=ROOT/'previews'/f.name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
        print('Poise: verified native font, WFF, semantic contract and previews')
if __name__=='__main__':run()
