#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Evaluate exact emitted WFF time expressions and verify assets and AOD."""
from pathlib import Path
import xml.etree.ElementTree as E
import math,re,json
ROOT=Path(__file__).resolve().parent.parent
xml=E.parse(ROOT/'res/raw/watchface.xml').getroot()
P={c:p for p in xml.iter() for c in p}
def expr_of(name,target='angle'):
 for p in xml.iter('PartImage'):
  i=p.find('Image')
  if i is not None and i.get('resource')==name:
   return next(t.get('value') for t in p.findall('Transform') if t.get('target')==target)
 raise AssertionError(name)
def group_expr(name):
 g=next(g for g in xml.iter('Group') if g.get('name')==name)
 return next(t.get('value') for t in g.findall('Transform') if t.get('target')=='angle')
def compile_wff(s):
 return compile(re.sub(r'\[([A-Z0-9_]+)\]',r'd["\1"]',s),'<native-wff>','eval')
env={'__builtins__':{},'clamp':lambda v,a,b:min(max(v,a),b),'sin':math.sin,'rad':math.radians,'round':lambda v:math.floor(v+0.5)}
exprs={name:compile_wff(expr_of(name)) for name in ['ring_teeth','lever_pawl','cog_left','cog_right','spokes','hour_0','minute_0','aod_hour_0','aod_minute_0']}
exprs['enamel']=compile_wff(group_expr('EnamelTooth_0'))
def frame_expr(prefix):
 for c in xml.iter('Condition'):
  if any(i.get('resource')==prefix+'0' for i in c.iter('Image')):
   ex=c.find('Expressions')
   first=ex[0].text
   assert first.endswith(' == 0')
   return compile_wff(first[:-5])
 raise AssertionError(prefix)
exprs['return_index']=frame_expr('return_')
exprs['spring_index']=frame_expr('spring_')
def ramp(u,a,b):
 x=min(max((u-a)/(b-a),0),1)
 return x*x*(3-2*x)
def model(sec,ms):
 u=ms/1000.0;t=sec+u
 h=(sec//3600)%24;m=(sec//60)%60;s=sec%60
 d={'HOUR_0_11':h%12,'HOUR_0_23':h,'MINUTE':m,'SECOND':s,'MILLISECOND':ms,'SECOND_MILLISECOND':s+u}
 phase=ramp(u,.858,.954)
 lift=ramp(u,.76,.858)-ramp(u,.954,1.0)
 beat=72*math.sin(4*math.pi*u)
 train=sec+phase
 expected={'ring_teeth':(phase%1)*6,'lever_pawl':-24*lift,'cog_left':(train%24)*15,'cog_right':-(train%27)*360/27,
 'spokes':beat,'hour_0':(t%43200)/120,'minute_0':(t%3600)/10,
 'aod_hour_0':(h%12)*30+m*.5,'aod_minute_0':m*6,'enamel':(s+phase)*6,
 'return_index':math.floor(lift*16+.5),'spring_index':math.floor((beat+72)/6+.5)}
 for name,code in exprs.items():
  actual=eval(code,env,{'d':d})
  assert math.isfinite(actual),(name,sec,ms)
  assert math.isclose(actual,expected[name],rel_tol=1e-10,abs_tol=1e-8),(name,sec,ms,actual,expected[name])
# All second boundaries through a local day, all subsecond positions in a
# full minute, and every minute boundary through day/night.
states=0
for sec in range(86400):
 model(sec,0);states+=1
for sec in range(60):
 for ms in range(1000):
  model(36000+sec,ms);states+=1
for sec in range(0,86400,60):
 for ms in (759,760,857,858,953,954,999):
  model(sec,ms);states+=1
aod=next(g for g in xml.iter('Group') if g.get('name')=='Ambient')
assert not re.search(r'\[(?:SECOND|MILLISECOND)',E.tostring(aod,encoding='unicode'))
for name in ('ActiveMechanism','ActiveHands'):
 g=next(g for g in xml.iter('Group') if g.get('name')==name)
 assert g.find('Variant').attrib=={'mode':'AMBIENT','target':'alpha','value':'0'}
slot=xml.find('.//ComplicationSlot')
assert slot.find('DefaultProviderPolicy').attrib=={'defaultSystemProvider':'EMPTY','defaultSystemProviderType':'EMPTY'}
assert slot.find('Complication[@type="EMPTY"]') is not None
assets={Path(f['path']).stem for f in json.loads((ROOT/'generated-assets.json').read_text())['files']}
for i in xml.iter('Image'):
 resource=i.get('resource')
 assert resource in assets or resource.startswith('[COMPLICATION.'),resource
for option in xml.findall('.//ListOption'):assert option.get('icon') in assets
print(f'Detent native: {states} exact time states, {len(exprs)} WFF expressions; AOD, slot and resources verified')
