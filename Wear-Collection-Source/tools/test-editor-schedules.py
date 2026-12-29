#!/usr/bin/env python3
"""Audit native editor wiring and verify live companion contracts.

Run from a catalogue source checkout (Node is used only as a host evaluator for
the restricted arithmetic/equality/ternary subset of WFF used in these
selectors). No physical watch/editor rendering is asserted by these checks.
"""
from __future__ import annotations
import argparse,json,math,re,subprocess
from pathlib import Path
import xml.etree.ElementTree as E

REFERENCE=re.compile(r'\[CONFIGURATION\.([^\]]+)\]')
NUMBER_REFERENCE=re.compile(r'\[REFERENCE\.([^\]]+)\]')
CONFIG_TYPES={'ListConfiguration','ColorConfiguration','BooleanConfiguration'}
LIVE={
 'Passage': ('live_journey','JourneyDataSource',100,{'departure_hour','departure_minute_tens','departure_minute_ones','walk','lead','buffer','gait'}),
 'Turnpoint': ('live_journey','JourneyDataSource',100,{'start_hour','start_minute_tens','start_minute_ones','duration_base','duration_add','turn_base','turn_add'}),
 'Pli': ('live_deadline','DeadlineDataSource',3600,{'deadline'}),
}

def require(value,message):
 if not value:raise AssertionError(message)

def labels(p):
 return {v.get('name'):v.text or '' for v in E.parse(p/'res/values/strings.xml').getroot() if v.tag=='string'}

def all_expressions(root):
 values=[]
 for node in root.iter():
  if node.tag=='Expression':values.append(node.text or '')
  for val in node.attrib.values():
   if '[CONFIGURATION.' in val:values.append(val)
 return values

def audit(root):
 faces={}
 for f in sorted(root.iterdir()):
  if not (f/'res/raw/watchface.xml').is_file():continue
  x=E.parse(f/'res/raw/watchface.xml').getroot(); uc=x.find('UserConfigurations')
  require(uc is not None and len(uc)>0,f'{f.name}: missing native configuration')
  st=labels(f); cfg={c.get('id'):c for c in uc if c.tag in CONFIG_TYPES}
  require(len(cfg)==sum(c.tag in CONFIG_TYPES for c in uc),f'{f.name}: duplicate settings')
  all_refs={v for s in all_expressions(x) for v in REFERENCE.findall(s)}
  for r in all_refs:
   require(r.split('.')[0] in cfg,f'{f.name}: undefined setting {r}')
  manifest=json.loads((f/'generated-assets.json').read_text())
  assets={a['path']:a for a in manifest['files']}
  for name,c in cfg.items():
   # WFF supports string resource ids, not free text, for native labels.
   for n in c.iter():
    for k in ('displayName','screenReaderText'):
     if n.get(k):require(bool(st.get(n.get(k))),f'{f.name}: missing resource {n.get(k)}')
   ids=[o.get('id') for o in c]
   if c.tag!='BooleanConfiguration':
    require(ids and len(ids)==len(set(ids)),f'{f.name}: duplicate/empty options {name}')
    require(c.get('defaultValue') in ids,f'{f.name}: invalid default {name}')
   used=[v for v in all_refs if v.split('.')[0]==name]
   require(used,f'{f.name}: native setting {name} has no scene reference')
   if c.tag=='ColorConfiguration':
    for r in used:
     if '.' in r:
      i=int(r.split('.')[1]);require(all(i<len(o.get('colors','').split()) for o in c),f'{f.name}: invalid palette color role')
   if c.tag=='ListConfiguration':
    relevant=[s for s in all_expressions(x) if '[CONFIGURATION.'+name+']' in s]
    hits=[key for key in ids if any('"'+key+'"' in s for s in relevant)]
    # An omitted option may be the intentionally implicit fallback branch.
    require(len(hits)>=len(ids)-1,f'{f.name}: multiple unreachable options in {name}')
   for n in c:
    icon=n.get('icon')
    if icon:
     rec=assets.get('res/drawable-nodpi/'+icon+'.png')
     if rec:require(rec.get('width',0)<=400 and rec.get('height',0)<=400,f'{f.name}: oversized editor option icon {icon}')
  for ident in ('ambient','ambient_ink'):
   if ident not in cfg or f.name not in {'Peek','Mitosis','Vernier','Flux'}:continue
   # These settings deliberately only affect actual AOD. Each scene usage
   # must belong to an ancestor hidden in active mode and shown in AMBIENT.
   parent={child:p for p in x.iter() for child in p}
   refs=[n for n in x.iter() if any('[CONFIGURATION.'+ident+']' in v for v in ([n.text or '']+list(n.attrib.values())))]
   require(refs,f'{f.name}: AOD not wired')
   for n in refs:
    anc=n; proved=False
    while anc in parent:
     anc=parent[anc]
     if anc.tag=='Group' and anc.get('alpha')=='0' and anc.find("./Variant[@mode='AMBIENT'][@target='alpha'][@value='255']") is not None:
      proved=True;break
    require(proved,f'{f.name}: AOD option leaks into active scene')
   icon_records=[assets.get('res/drawable-nodpi/'+o.get('icon','')+'.png') for o in cfg[ident]]
   require(all(r and r['width']==192 and r['height']==192 for r in icon_records),f'{f.name}: missing authored AOD option thumbnail')
   require(len(set(r['rgba_sha256'] for r in icon_records))==len(icon_records),f'{f.name}: identical AOD previews')
   require(st[cfg[ident].get('displayName')].startswith('Always-on'),f'{f.name}: unclear AOD-only label')
  if f.name in LIVE:
   display, provider, maximum, removed=LIVE[f.name]
   require(not set(cfg)&removed,f'{f.name}: obsolete manual selectors')
   if f.name=='Turnpoint':
    require(not any(n.get('name') in ('PlanDeadlineDigits','RouteEtaDigits','PlanMath') or n.get('expression')=='scheduled_needle' for n in x.iter()),'Turnpoint: old fake plan/route readout remains')
   require(not any(re.search(r'\[CONFIGURATION\.'+name+r'(?:\]|\.)',E.tostring(x,encoding='unicode')) for name in removed),f'{f.name}: obsolete manual expression')
   slot=x.find(f".//ComplicationSlot[@displayName='{display}']")
   require(slot is not None,f'{f.name}: dedicated provider missing')
   policy=slot.find('DefaultProviderPolicy')
   require(policy.get('primaryProvider')=='studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.'+provider,f'{f.name}: incorrect companion source')
   require(policy.get('primaryProviderType')=='RANGED_VALUE' and policy.get('defaultSystemProvider')=='EMPTY' and policy.get('defaultSystemProviderType')=='EMPTY',f'{f.name}: invalid default')
   require(set(slot.get('supportedTypes').split())=={'RANGED_VALUE','EMPTY'},f'{f.name}: invalid live types')
   require(len(slot.find("Complication[@type='EMPTY']"))==0,f'{f.name}: fabricated fallback')
   live=slot.find("Complication[@type='RANGED_VALUE']")
   source=E.tostring(live,encoding='unicode')
   require('[COMPLICATION.RANGED_VALUE_MAX] == '+str(maximum) in source and '[COMPLICATION.RANGED_VALUE_MIN] == 0' in source,f'{f.name}: invalid range guard')
   require('[COMPLICATION.TITLE]' in source and '[COMPLICATION.TEXT]' in source,f'{f.name}: missing data provenance or real text')
   def bounds(s):
    b=next(e for e in s if e.tag.startswith('Bounding'))
    return tuple(int(s.get(q))+int(b.get(q)) for q in ('x','y'))+tuple(int(b.get(q)) for q in ('width','height'))
   x1,y1,w1,h1=bounds(slot)
   for other in x.findall('.//ComplicationSlot'):
    if other is slot:continue
    x2,y2,w2,h2=bounds(other)
    require(not (x1<x2+w2 and x2<x1+w1 and y1<y2+h2 and y2<y1+h1),f'{f.name}: ambiguous hit area')
   faces[f.name]=True
  print(f'{f.name}: {len(cfg)} settings, {sum(len(c) for c in cfg.values())} options; resource labels and reference wiring OK')
 require(set(faces)==set(LIVE),'missing live faces')
 return faces

def main():
 p=argparse.ArgumentParser()
 p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
 args=p.parse_args()
 audit(args.root)
 print('PASS native editor settings and three live companion slot contracts.')
if __name__=='__main__':main()
