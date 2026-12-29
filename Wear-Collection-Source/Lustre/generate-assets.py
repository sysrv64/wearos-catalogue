#!/usr/bin/env python3
"""Build and verify the exact authoring assets in a disposable stage."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
M=R/'generated-assets.json'
def apply_palette_expansion(stage):
    policy_path=stage/'source/palette-expansion.json'
    if not policy_path.is_file():return
    spec=importlib.util.spec_from_file_location('palette_expansion',R.parent/'tools/palette-expansion.py')
    pe=importlib.util.module_from_spec(spec);spec.loader.exec_module(pe)
    policy=json.loads(policy_path.read_text())
    xmlpath=stage/'res/raw/watchface.xml'
    xml=ET.parse(xmlpath);root=xml.getroot();cfgs=root.find('UserConfigurations')
    for settings in policy['settings']:
        key=settings['id']
        cfg=next(x for x in cfgs if x.get('id')==key)
        options=[tuple(x) for x in settings['options']]
        for opt_id,_label,_hue in options:
            ET.SubElement(cfg,'ListOption',{'id':opt_id,'displayName':f'palette_extra_{key}_{opt_id}'})
        pe.expand_conditions(root,key,cfg.get('defaultValue'),options,{},settings.get('filter_art',False))
    ET.indent(xml,space='  ')
    xml.write(xmlpath,encoding='utf-8',xml_declaration=True)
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
        apply_palette_expansion(stage)
        if (stage/'res/raw/watchface.xml').read_bytes()!=(R/'res/raw/watchface.xml').read_bytes():raise RuntimeError('Canonical WFF source out of sync')
        verify(stage,manifest)
        for r in manifest['files']:
            p=R/r['path'];p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.generated.tmp')
            shutil.copyfile(stage/r['path'],tmp);os.replace(tmp,p)
        for p in (stage/'previews').glob('*.png'):
            dst=R/'previews'/p.name;dst.parent.mkdir(exist_ok=True);shutil.copyfile(p,dst)
    print('Lustre: generated and verified',len(manifest['files']),'assets')
if __name__=='__main__':main()
