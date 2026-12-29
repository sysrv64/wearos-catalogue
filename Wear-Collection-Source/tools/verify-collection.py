#!/usr/bin/env python3
"""Validate each shipped WFF APK/resource pair with SDK and Google tools."""
from pathlib import Path
from xml.etree import ElementTree as E
from zipfile import ZipFile
from concurrent.futures import ThreadPoolExecutor
import argparse,hashlib,json,subprocess
from wff_project import native_build_spec
ROOT=Path(__file__).resolve().parents[1]
A="{http://schemas.android.com/apk/res/android}"
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--tools',type=Path,required=True)
 p.add_argument('--apk-dir',type=Path,required=True,help='APK directory produced by the collection build.py')
 p.add_argument('--validator',type=Path,required=True)
 p.add_argument('--memory',type=Path,required=True)
 p.add_argument('--workers',type=int,default=2)
 p.add_argument('--face',action='append',help='Limit verification to a face ID or folder; default all')
 p.add_argument('--out',type=Path,default=ROOT/'verification')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 catalog=json.loads((ROOT/'catalog.json').read_text())['faces']
 assert len(catalog)==len({e['id'] for e in catalog}),"Duplicate face ID"
 seen=set()
 jobs=[]
 selected=set(a.face or [])
 matched=set()
 for e in catalog:
  meta=ROOT/e['metadata'];d=meta.parent;data=json.loads(meta.read_text())
  m=E.parse(d/'AndroidManifest.xml').getroot();pkg=m.get('package');assert pkg and pkg not in seen,pkg
  seen.add(pkg);version,apk_name=native_build_spec(d)
  assert any(x.get(A+'name')=='android.hardware.type.watch' for x in m.findall('uses-feature'))
  assert not m.findall('uses-permission')
  app=m.find('application')
  assert app.get(A+'hasCode')=='false'
  if not selected or e['id'] in selected or d.name in selected:
   matched.update({e['id'],d.name}&selected)
   jobs.append((e,d,data,pkg,version,apk_name))
 if selected-matched:p.error('Unknown face selection: '+', '.join(sorted(selected-matched)))
 def verify(job):
  e,d,data,pkg,version,apk_name=job
  apk=a.apk_dir/apk_name;xml=d/data['files']['watchface'];log=[]
  def run(cmd):
   x=subprocess.run([str(z) for z in cmd],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
   log.append(x.stdout)
   if x.returncode: raise RuntimeError(f"{e['name']}: {cmd[0]} failed\n{x.stdout}")
   return x.stdout
  try:
   root=E.parse(xml).getroot();assert root.tag=='WatchFace'
   assert any(x.get('mode')=='AMBIENT' for x in root.iter('Variant'))
   assert root.find('Scene') is not None
   with ZipFile(apk) as z:
    assert z.testzip() is None
    assert z.read('res/raw/watchface.xml')==xml.read_bytes()
    legal=d/'assets/licenses'
    if legal.is_dir():
     assert (legal/'GPL-3.0.txt').is_file() and (legal/'WATCH-FACES-NOTICE.txt').is_file()
     for f in legal.rglob('*'):
      if f.is_file():assert z.read('assets/licenses/'+f.relative_to(legal).as_posix())==f.read_bytes(), f
    assert not any(n.endswith('.dex') or n.endswith('.so') for n in z.namelist())
   val=run(['java','-jar',a.validator,str(version),xml])
   assert (
       "Validation succeeded" in val or "PASS" in val or "valid" in val.lower()
   ),val
   run([a.tools/'apksigner','verify','--verbose','--print-certs',apk])
   run([a.tools/'zipalign','-c','4',apk])
   badging=run([a.tools/'aapt2','dump','badging',apk])
   assert pkg in badging and 'android.hardware.type.watch' in badging
   assert 'uses-permission:' not in badging
   mem=run(['java','-jar',a.memory,'--watch-face',apk,'--schema-version',str(version),'--ambient-limit-mb','10','--active-limit-mb','100','--apply-v1-offload-limitations','--estimate-optimization'])
   assert 'PASS' in mem,mem
   info={'id':e['id'],'name':e['name'],'package':pkg,'declared_wff':version,'apk':apk.name,'sha256':hashlib.sha256(apk.read_bytes()).hexdigest(),'bytes':apk.stat().st_size,'wff_validation':'PASS','memory':'PASS','signature':'PASS','alignment':'PASS','resource_integrity':'PASS','hardware_tested':False}
   print(e['name'],'PASS',flush=True)
   return info
  finally:
   (a.out/(e['id']+'.log')).write_text('\n'.join(log))
 with ThreadPoolExecutor(max_workers=max(1,min(a.workers,4))) as e:
  results=list(e.map(verify,jobs))
 (a.out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
 print(f'{len(results)}/{len(jobs)} passed.')
if __name__=='__main__':main()
