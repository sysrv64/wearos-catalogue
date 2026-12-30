"""Validate the source-only collection and all native editor metadata."""
import json, re, argparse
from pathlib import Path
from xml.etree import ElementTree as E
from normalize_wff import safe_parse, verify_tree
from flavor_metadata import SETTING_TYPES, validate_flavors
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
def req(ok,msg):
 if not ok:raise ValueError(msg)
def local(d,p):
 x=(d/p).resolve();req(x.is_relative_to(ROOT) and x.is_file(),f"Missing local source {x}");return x
args=argparse.ArgumentParser(description=__doc__)
args.add_argument("--require-generated",action="store_true")
args=args.parse_args()
faces=read(ROOT/'catalog.json')['faces']
editor=read(ROOT/'EDITOR-CATALOG.json')['faces'];by={x['id']:x for x in editor};seen=set()
for e in faces:
 p=local(ROOT,e['metadata']);m=read(p);d=p.parent
 req(m['id']==e['id'] and m['name']==e['name'] and m['kind']=='watchface',f"Catalog mismatch {p}")
 req(m['id'] not in seen,'Duplicate ID');seen.add(m['id'])
 for k in ['idea','description','how_to_read','motion','aod']:req(m[k].strip(),f"{p}: missing {k}")
 req(isinstance(m.get("summary"),str) and 20<=len(m["summary"].strip())<=160 and "\n" not in m["summary"],f"{p}: missing or invalid short English summary")
 generated=set()
 if (d/'generated-assets.json').is_file():
  g=read(d/'generated-assets.json');req(g['schema']==1 and g['files'],f"{p}: asset manifest")
  for entry in g['files']:
   rel=Path(entry['path']);req(not rel.is_absolute() and '..' not in rel.parts, f"{p}: unsafe generated path")
   req(entry['path'] not in generated,f"{p}: duplicate generated path");generated.add(entry['path'])
   req(re.fullmatch('[0-9a-f]{64}',entry.get('rgba_sha256',entry.get('sha256',''))) is not None,f"{p}: missing digest")
   if args.require_generated:local(d,entry['path'])
 for k,v in m['files'].items():
  if v in generated and not args.require_generated and not (d/v).exists():continue
  local(d,v)
 for k in ['source','watchface','manifest','picker_preview']:req(k in m['files'],f"{p}: {k}")
 req('apk' not in m['files'] and 'active' not in m['files'] and 'aod' not in m['files'],'Render/APK duplications')
 req('artifacts' not in m,'Obsolete distribution artifact metadata')
 info=E.parse(d/'res/xml/watch_face_info.xml').getroot()
 req(info.find('Editable').get('value')=='true',f"{p}: not editable")
 w=safe_parse((d/'res/raw/watchface.xml').read_bytes());verify_tree(w);u=w.find('UserConfigurations')
 record=by[m['id']];r=record['settings'];settings=[x for x in u if x.tag in SETTING_TYPES]
 req(all(x.tag in SETTING_TYPES | {'Flavors'} for x in u),f"{p}: unsupported user configuration type")
 labels={x.get("name"):"".join(x.itertext()) for x in E.parse(d/"res/values/strings.xml").getroot().findall("string")}
 validate_flavors(w,info,record.get('flavors'),labels)
 req(m.get('editor',{}).get('flavors')==record.get('flavors'),f"{p}: face/editor flavor metadata mismatch")
 req(len(settings)==len(r) and len(r)>0,f"{p}: editor mismatch")
 for x,y in zip(settings,r):
  req(x.get('id')==y['id'] and x.get('defaultValue')==y['default'],f"{p}: editor mismatch")
  req(x.tag==y['type'] and [c.get('id') for c in x]==[o['id'] for o in y['options']],f"{p}: editor configuration type/option mismatch")
  if x.tag=='ColorConfiguration' and len(x[0].get('colors','').split())>1:
   req(f"[CONFIGURATION.{x.get('id')}]" not in (d/'res/raw/watchface.xml').read_text(),f"{p}: multi-role color requires role index")
  req(x.get('defaultValue') in [c.get('id') for c in x],f"{p}: invalid default")
  req(re.search(r'\[CONFIGURATION\.'+re.escape(x.get('id'))+r'(?:\.|\])',(d/'res/raw/watchface.xml').read_text()),f"{p}: unused native control")
 slots=w.findall('./Scene//ComplicationSlot'); req(slots and len(slots)<=8,f"{p}: missing native provider slots")
 req(any('palette' in t['id'].lower() or t['id'] in {'phosphor','field_color','paper','pigment'} or 'palette' in t['label'].lower() or t['type']=='ColorConfiguration' for t in r),f"{p}: no palette")
 sr=by[m['id']]['complication_slots'];req(len(sr)==len(slots),f"{p}: slot metadata mismatch")
 for v in slots:
  req(v.get('isCustomizable','TRUE')!='FALSE',f"{p}: slot not selectable")
  req(set(v.get('supportedTypes','').split())<={c.get('type') for c in v.findall('Complication')},f"{p}: missing type renderer")
 print(m['name'],len(r),'native settings,',len(slots),'provider slots')
req(len(seen)==len(faces)==len(editor),'Catalog and editor counts differ')
req(not list(ROOT.rglob('*.apk')),'Source archive contains APK')
print(len(faces),'source-only projects; all code links and editor metadata checked.')
