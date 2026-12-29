#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
def record(p,r):
 f=p/r
 if f.suffix=='.png':
  with Image.open(f) as im:return dict(path=str(r),width=im.width,height=im.height,rgba_sha256=hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest())
 return dict(path=str(r),sha256=hashlib.sha256(f.read_bytes()).hexdigest())
a=argparse.ArgumentParser();a.add_argument('--record',action='store_true');a=a.parse_args()
with tempfile.TemporaryDirectory(prefix='inlay-') as tmp:
 stage=Path(tmp);(stage/'res/raw').mkdir(parents=True);(stage/'source').mkdir()
 subprocess.run([os.environ.get('NODE','node'),str(root/'source/concept/native.cjs'),str(stage)],check=True)
 subprocess.run([sys.executable,str(root/'source/generate.py'),str(stage)],check=True)
 files=[record(stage,p.relative_to(stage)) for p in sorted((stage/'res/drawable-nodpi').glob('*.png'))]
 outputs=[record(stage,Path(p)) for p in ['res/raw/watchface.xml','source/verity-contract.xml']]
 m=dict(schema=1,face='Inlay',entrypoint='generate-assets.py',files=files,source_outputs=outputs)
 mf=root/'generated-assets.json'
 if a.record:mf.write_text(json.dumps(m,indent=2)+'\n')
 elif json.loads(mf.read_text())!=m:raise RuntimeError('Generated resource digest mismatch')
 for row in files+outputs:
  r=Path(row['path']);dst=root/r
  if dst.is_symlink() or not dst.resolve().is_relative_to(root):raise RuntimeError('Unsafe output')
  dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/r,dst)
 for f in (stage/'previews').glob('*.png'):
  dst=root/'previews'/f.name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
print('Inlay regenerated and verified',len(files),'resources')
