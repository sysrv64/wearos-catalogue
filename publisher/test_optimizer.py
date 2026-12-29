#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import io,json,tempfile,unittest,shutil,zipfile
from pathlib import Path
from PIL import Image
from optimize_generated import verify,sha,lossless_webp
from wearhyst import verify_link_inputs, verified_tuck_proof
from publish_catalogue import all_files

class Proof(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)
  self.src=self.root/'source';self.dst=self.root/'dest';self.src.mkdir()
  self.f=self.src/'A';self.f.mkdir()
  (self.src/'catalog.json').write_text(json.dumps({'faces':[{'id':'a','metadata':'A/face.json'}]}))
  for path in ('AndroidManifest.xml','res/raw/watchface.xml','res/xml/watch_face_info.xml','assets/licenses/GPL-3.0.txt','assets/licenses/WATCH-FACES-NOTICE.txt','face.json'):
   p=self.f/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'fixture')
  im=Image.new('RGBA',(120,100))
  im.putdata([(x%4,10,30,255 if x%3 else 0) for x in range(12000)])
  def png(level):
   b=io.BytesIO();im.save(b,format='PNG',compress_level=level);return b.getvalue()
  self.original=png(0);self.optimized=png(9)
  self.raw=im.tobytes();self.rel='res/drawable-nodpi/img.png'
  for x,data in [(self.rel,self.original),('res/drawable-nodpi/preview.png',self.optimized)]:
   p=self.f/x;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  shutil.copytree(self.src,self.dst)
  (self.dst/'A'/self.rel).write_bytes(self.optimized)
  self.row=dict(path='A/'+self.rel,output='A/'+self.rel,before=len(self.original),after=len(self.optimized),input_sha256=sha(self.original),output_sha256=sha(self.optimized),method='png-exact',rgba_sha256=sha(self.raw),reason=None)
 def tearDown(self):self.t.cleanup()
 def report(self):
  (self.dst/'optimizer-report.json').write_text(json.dumps(dict(schema=1,items=[self.row],resources=1,changed=1,webp=0,input_bytes=self.row['before'],output_bytes=self.row['after'],saved_bytes=self.row['before']-self.row['after'])))
 def test_exact(self):
  self.report();verify(self.src,self.dst)
 def test_signed_proof_binding(self):
  self.report();verify(self.src,self.dst)
  faces={'a':self.dst/'A'};index={'faces':[{'id':'a'}]}
  proof=verified_tuck_proof(self.dst,faces,index);self.assertTrue(proof.startswith(b'TUCK1\n'))
  (self.dst/'A'/self.rel).write_bytes(self.original)
  with self.assertRaises(ValueError):verified_tuck_proof(self.dst,faces,index)
 def test_unsigned_optimizer_report_refused(self):
  self.report()
  with self.assertRaises(ValueError):verified_tuck_proof(self.dst,{'a':self.dst/'A'},{'faces':[{'id':'a'}]})
 def test_tampered_hash(self):
  self.row['output_sha256']='0'*64;self.report()
  with self.assertRaises(ValueError):verify(self.src,self.dst)
 def test_preview_drift(self):
  (self.dst/'A/res/drawable-nodpi/preview.png').write_bytes(self.original)
  self.report()
  with self.assertRaises(ValueError):verify(self.src,self.dst)
 def test_renamed_resource(self):
  self.row['output']='A/res/drawable-nodpi/wrong.png';self.report()
  with self.assertRaises(ValueError):verify(self.src,self.dst)
 def test_changed_hidden_rgb(self):
  im=Image.frombytes('RGBA',(120,100),self.raw);im.putpixel((0,0),(230,0,0,0))
  b=io.BytesIO();im.save(b,format='PNG',compress_level=9);data=b.getvalue()
  (self.dst/'A'/self.rel).write_bytes(data)
  self.row.update(output_sha256=sha(data),after=len(data));self.report()
  with self.assertRaises(ValueError):verify(self.src,self.dst)
 def test_link_input_identity(self):
  pub=self.root/'pub';pub.mkdir()
  bundle=pub/'bundle.zip'
  with zipfile.ZipFile(bundle,'w') as z:
   for path in all_files(self.f):z.write(self.f/path,path)
  preview=pub/'preview.png';preview.write_bytes((self.f/'res/drawable-nodpi/preview.png').read_bytes())
  rec={'id':'a','bundle':{'path':'bundle.zip','sha256':sha(bundle.read_bytes())},'preview':{'path':'preview.png','sha256':sha(preview.read_bytes())}}
  verify_link_inputs(self.f,pub,rec)
  (self.f/self.rel).write_bytes(self.optimized)
  with self.assertRaises(ValueError):verify_link_inputs(self.f,pub,rec)

if __name__=='__main__':unittest.main()
