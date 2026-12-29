#!/usr/bin/env python3
"""Offline exhaustive branch/priority/fixture check for the native editor XML.

Evaluates only the expression grammar used in these three projects.
This validates declarative selections, not a Wear OS renderer.
"""
from pathlib import Path
import argparse, itertools, re, xml.etree.ElementTree as E
from PIL import Image, ImageChops
import json
parser=argparse.ArgumentParser()
parser.add_argument('project',type=Path)
arg=parser.parse_args()
p=arg.project;root=E.parse(p/'res/raw/watchface.xml').getroot()
cfg=root.find('UserConfigurations');strings=E.parse(p/'res/values/strings.xml')
labels={x.get('name') for x in strings.getroot().findall('string')}
opts={x.get('id'):[y.get('id') for y in x.findall('ListOption')] for x in cfg}
defaults={x.get('id'):x.get('defaultValue') for x in cfg}
assert all(defaults[k] in v for k,v in opts.items())
assert all(x.get('displayName') in labels for x in cfg.iter() if x.tag in ('ListConfiguration','ListOption'))
assert E.parse(p/'res/xml/watch_face_info.xml').getroot().find('Editable').get('value')=='true'
def evaluate(expr,c,data):
 expr=expr.replace('([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12])','([HOUR_0_23] if [IS_24_HOUR_MODE] else [HOUR_1_12])')
 expr=re.sub(r'\[CONFIGURATION\.([a-z_]+)\]',lambda m:repr(c[m[1]]),expr)
 expr=re.sub(r'\[([A-Z0-9_]+)\]',lambda m:str(data[m[1]]),expr)
 expr=expr.replace('&&',' and ').replace('||',' or ')
 return bool(eval(expr,{'__builtins__':{},'round':lambda n:int(n+.5)},{}))
def selected(c,h,m,s,d,w,hr,night,twelve=False):
 data={'HOUR_0_23':h,'HOUR_1_12':h%12 or 12,'IS_24_HOUR_MODE':not twelve,'MINUTE':m,'SECOND':s,'DAY':d,'DAY_OF_WEEK':w,'HEART_RATE':hr}
 def go(n):
  if n.tag=='Condition':
   table={e.get('name'):evaluate(e.text,c,data) for e in n.find('Expressions')}
   for cmp in n.findall('Compare'):
    if table[cmp.get('expression')]:yield from go(cmp)
  elif n.tag=='PartImage':
   yield n
  else:
   for child in n:yield from go(child)
 g=root.find('Scene').find(f"Group[@name='{ 'Ambient' if night else 'Active'}']")
 return list(go(g))
def names(*args,**kw):
 return [node.find('Image').get('resource') for node in selected(*args,**kw)]
fixtures=[(0,0,0,1,1,0),(8,58,15,31,7,72),(11,11,30,31,7,300),(12,0,45,1,1,301),(23,59,59,31,7,72)]
n=0
for vals in itertools.product(*opts.values()):
 c=dict(zip(opts,vals))
 for h,m,s,d,w,hr in fixtures:
  for twelve in (False,True):
   for mode in (False,True):
    x=names(c,h,m,s,d,w,hr,mode,twelve)
    assert len(set(x))==len(x),(c,x)
    assert ('ahour_' if mode else 'hour_')+str(h%12 or 12 if twelve else h) in x,(c,h,m,mode,x)
    assert ('aminute_' if mode else 'minute_')+str(m) in x
    if mode:
     assert x==names(c,h,m,(s+13)%60,d,w,hr,mode,twelve),(c,x)
    elif p.name=='Vernier':
     assert ((f'strip_{m}' in x) if c['scale']=='full' else ('scale_ticks' in x))
     assert (f'date_{d}' in x)==(c['calendar']=='show')
    elif p.name=='Peek':
     assert f'pupils_{s if c["eyes"]=="tracking" else 0}' in x
     assert any(y.startswith('tail_') for y in x)==(c['tail']!='hidden')
    elif p.name=='Mitosis':
     assert (f'membrane_{s}' in x if c['membrane']=='living' else 'membrane_steady' in x)
     assert (f'date_{d}' in x)==(c['readings'] in ('both','date'))
     assert any(y.startswith('pulse_') for y in x)==(c['readings'] in ('both','pulse'))
    for y in x:assert (p/'res/drawable-nodpi'/f'{y}.png').is_file()
    n+=1
print(f'{p.name}: {len(opts)} settings, {len(list(itertools.product(*opts.values())))} configurations; {n} fixture/mode/time-format cases passed')
