# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the exact Inter opsz=22/wght=700 outline subset from pinned upstream bytes."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset
source=Path(__file__).resolve().parent/'concept'
dest=Path(sys.argv[1])/'res/font/overlap_inter.ttf';dest.parent.mkdir(exist_ok=True,parents=True)
url,digest=json.loads((source/'fonts.json').read_text())['Inter.ttf']
url=url.replace('/main/','/bd8f81ddb5c74d5c8897b36ad88b440266245103/')
with tempfile.TemporaryDirectory() as tmp:
 path=Path(os.environ.get('OVERLAP_INTER',str(Path(tmp)/'Inter.ttf')))
 if not path.is_file():subprocess.run(['curl','-fsSL','--retry','2','--max-time','45',url,'-o',str(path)],check=True)
 if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise RuntimeError('Inter source hash mismatch')
 face=instantiateVariableFont(TTFont(path,recalcTimestamp=False),{'opsz':22,'wght':700},inplace=True)
 for key in ('name',):
  for entry in face[key].names:
   if entry.nameID in (1,3,4,6,16,17):
    value={1:'Overlap Lettering',3:'OverlapLettering-700',4:'Overlap Lettering Bold',6:'OverlapLettering-Bold',16:'Overlap Lettering',17:'Bold'}[entry.nameID]
    entry.string=value.encode(entry.getEncoding())
 opts=subset.Options();opts.recalc_timestamp=False;opts.name_IDs=['*'];opts.name_legacy=True;opts.name_languages=['*'];sub=subset.Subsetter(options=opts)
 sub.populate(text='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -.:hmind+');sub.subset(face)
 face.recalcTimestamp=False;face.save(dest,reorderTables=True)
