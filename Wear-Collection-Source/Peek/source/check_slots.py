#!/usr/bin/env python3
"""Offline WFF complication structure, provider branch and collision QA.
No live providers or Wear OS renderer are emulated."""
from pathlib import Path
import argparse,itertools,re,json,xml.etree.ElementTree as E
from PIL import Image, ImageChops, ImageFilter
p=argparse.ArgumentParser();p.add_argument('project',type=Path);args=p.parse_args();root=E.parse(args.project/'res/raw/watchface.xml').getroot()
slots=root.findall('./Scene/ComplicationSlot');assert len(slots)==2
assert len({x.get('slotId') for x in slots})==2
labels={x.get('name') for x in E.parse(args.project/'res/values/strings.xml').getroot()}
palette=root.find('./UserConfigurations/ListConfiguration[@id="palette"]')
assert palette.get('defaultValue')=='original'
opts=[c.get('id') for c in palette]
policy=json.loads((args.project/'source/palette-expansion.json').read_text())['settings'][0]
assert len(opts)==3+len(policy['options'])
assert opts[3:]==[option[0] for option in policy['options']]
def evaluate(expr,config,data):
 expr=expr.replace('[CONFIGURATION.palette]',repr(config))
 expr=re.sub(r'\[COMPLICATION\.([A-Z_]+)\]',lambda m:repr(data[m[1]]),expr)
 expr=re.sub(r'\bnull\b','None',expr).replace('&&',' and ').replace('||',' or ')
 expr=re.sub(r'!(?!=)',' not ',expr).strip()
 return bool(eval(expr,{'__builtins__':{}},{}))
def shown(node,config,data,night):
 if node.tag=='Condition':
  exprs={x.get('name'):x.text for x in node.find('Expressions')}
  for c in node.findall('Compare'):
   if evaluate(exprs[c.get('expression')],config,data):
    yield from shown(c,config,data,night);return
 elif node.tag=='Group':
  visible=node.get('alpha','255')=='255'
  if night:
   v=node.find('Variant[@mode="AMBIENT"][@target="alpha"]')
   if v is not None:visible=v.get('value')=='255'
  if visible:
   for c in node:yield from shown(c,config,data,night)
 elif node.tag in ('PartImage','PartText'):yield node
 else:
  for c in node:yield from shown(c,config,data,night)
# Check all art positions at all times/palettes by union of alpha masks; 5px clearance.
union=Image.new('L',(480,480))
seen=set()
for grp in root.findall('./Scene/Group'):
 for pi in grp.iter('PartImage'):
  r=pi.find('Image').get('resource');x,y,w,h=(int(pi.get(k)) for k in ('x','y','width','height'))
  key=(r,x,y,w,h)
  if key in seen:continue
  seen.add(key);a=Image.open(args.project/'res/drawable-nodpi'/f'{r}.png').convert('RGBA').getchannel('A').resize((w,h))
  lay=Image.new('L',(480,480));lay.paste(a,(x,y));union=ImageChops.lighter(union,lay)
union=union.filter(ImageFilter.MaxFilter(11))
count=0
for slot in slots:
 assert slot.get('displayName') in labels and slot.get('isCustomizable')=='TRUE'
 assert slot.find('DefaultProviderPolicy').attrib=={'defaultSystemProvider':'EMPTY','defaultSystemProviderType':'EMPTY'}
 types=set(slot.get('supportedTypes').split());assert types=={'SHORT_TEXT','RANGED_VALUE','GOAL_PROGRESS','MONOCHROMATIC_IMAGE','EMPTY'}
 assert set(x.get('type') for x in slot.findall('Complication'))==types
 assert not list(slot.find('Complication[@type="EMPTY"]'))
 x,y,w,h=(int(slot.get(k)) for k in ('x','y','width','height'))
 assert union.crop((x,y,x+w,y+h)).point(lambda x:255 if x>20 else 0).getbbox() is None
 assert all((xx-239.5)**2+(yy-239.5)**2<=235**2 for xx,yy in [(x,y),(x+w-1,y),(x,y+h-1),(x+w-1,y+h-1)])
 for typ,pal,night,icon,ambient,title,txt in itertools.product(types-{'EMPTY'},opts,(False,True),(None,'provider_icon'),(None,'ambient_icon'),(None,'Provider title'),(None,'42')):
  data={'MONOCHROMATIC_IMAGE':icon,'MONOCHROMATIC_IMAGE_AMBIENT':ambient,'TITLE':title,'TEXT':txt}
  active_nodes=list(shown(slot.find(f'Complication[@type="{typ}"]'),pal,data,night))
  icons=[a.find('Image').get('resource') for a in active_nodes if a.tag=='PartImage']
  texts=[a.find('./Text/Font/Template/Parameter').get('expression') for a in active_nodes if a.tag=='PartText']
  expected='[COMPLICATION.MONOCHROMATIC_IMAGE_AMBIENT]' if night and ambient else '[COMPLICATION.MONOCHROMATIC_IMAGE]' if icon else 'slot_monitoring'
  if typ=='MONOCHROMATIC_IMAGE':assert icons==[expected] and not texts
  elif not (ambient and night or icon) and title:
   assert not icons and len(texts)==2 and texts[0]=='[COMPLICATION.TITLE]'
  else:
   assert icons==[expected] and len(texts)==1
  if typ in ('RANGED_VALUE','GOAL_PROGRESS'):
   assert 'numberFormat' in texts[-1] and 'COMPLICATION.'+('RANGED_VALUE_VALUE' if typ=='RANGED_VALUE' else 'GOAL_PROGRESS_VALUE') in texts[-1]
  count+=1
print(f'{args.project.name}: {len(slots)} slots, {len(opts)} palettes, {count} optional icon/title/text and ambient branches verified; all slot rectangles clear full art union +5 px and circular radius 235.')
