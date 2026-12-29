"""Check emitted native conditions, exact split-flap math and resource coverage."""
import math,re,xml.etree.ElementTree as E
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
W=E.parse(ROOT/'res/raw/watchface.xml').getroot()
A=next(g for g in W.iter('Group') if g.get('name')=='Active')
B=next(g for g in W.iter('Group') if g.get('name')=='Ambient')
def clamp(x,a,b):return max(a,min(b,x))
def compile_expr(e):
 s=re.sub(r'\[([^\]]+)\]',lambda m:'d['+repr(m[1])+']',e).replace('&&',' and ').replace('||',' or ')
 s=re.sub(r'!(?!=)',' not ',s)
 code=compile(s.strip(),'<generated WFF>','eval')
 return lambda d:eval(code,{'__builtins__':{},'clamp':clamp,'cos':math.cos,'rad':math.radians,'abs':abs,'round':round}, {'d':d})
def ex(c):return compile_expr(c.find('Expressions/Expression').text)
def named(g,name):return [c for c in g.iter('Condition') if c.find('Expressions/Expression').get('name')==name]
rest=list(map(ex,named(A,'rest')));flip=list(map(ex,named(A,'flipping')))
assert len(rest)==len(flip)==2
leaves=[g for g in A.iter('Group') if g.get('name') in ('UpperLeaf','LowerLeaf')]
assert len(leaves)==4
values=[{t.get('target'):compile_expr(t.get('value')) for t in q.findall('Transform')} for q in leaves]
def orig_z(s,delay):
 t=clamp((s-delay)/.64,0,1);return math.cos(math.pi*t*t*(3-2*t))
cases=0
for minute in range(1440):
 for s in [0,.001,.04,.085,.086,.32,.4,.639,.64,.724,.725,59.999]:
  for mode in ['full','still']:
   d={'SECOND_MILLISECOND':s,'MINUTE':minute%60,'HOUR_0_23':minute//60,'CONFIGURATION.motion':mode}
   for i,delay in enumerate([.085,0]):
    expected=mode=='full' and s<.64+delay and (i==1 or minute%60==0)
    assert flip[i](d)==expected and rest[i](d)!=expected
    if expected:
     z=orig_z(s,delay);j=2*i+int(z<0)
     stretch=values[j]['scaleY'](d)
     assert abs(stretch-abs(z))<1e-9
     assert abs(values[j]['scaleX'](d)-(1+.036*(1-abs(z))))<1e-9
     assert 0<=stretch<=1 and leaves[j].get('pivotY')==('0' if z<0 else '1')
    cases+=1
# Every pair selector must be a total, unique mapping including 00 and rollover.
# Evaluate all emitted native digit conditions for their source range.
checked=0
for c in W.iter('Condition'):
 p=c.find('Expressions')
 ee=list(p)
 if len(ee) not in (24,60):continue
 h=len(ee)==24;n=24 if h else 60
 f=[compile_expr(e.text) for e in ee]
 for k in range(n):
  d={'HOUR_0_23':k,'MINUTE':k}
  matches=[j for j,g in enumerate(f) if g(d)]
  assert len(matches)==1
  j=matches[0];r=c.findall('Compare')[j].find('PartImage/Image').get('resource')
  expected=(k-1)%n if '+23' in ee[0].text or '+59' in ee[0].text else k
  assert r.endswith(f'{expected:02d}'),(r,expected)
  checked+=1
# All 16 documented weather codes plus unknown future values are exhaustive for
# day/night, current/forecast and unavailable data. Test real generated branches.
for f,branch in [(False,'CurrentBackdrop'),(True,'ForecastBackdrop')]:
 c=named(A,branch)[0];sub=c.find('Compare')
 if len(sub)==1 and sub[0].tag=='Group' and sub[0].get('name','').startswith('NormalizedBranch_'):
  sub=sub[0]
 art=[ex(x) for x in sub.findall('Condition')]
 assert len(art)==5
 pre='WEATHER.HOURS.3.' if f else 'WEATHER.'
 for day in [False,True]:
  for available in [False,True]:
   for kind in range(-1,18):
    d={pre+'IS_AVAILABLE':available,pre+'CONDITION':kind,pre+'IS_DAY':day}
    hit=[i for i,v in enumerate(art) if v(d)]
    assert len(hit)==1
    expected=4 if not available or kind==0 else 1 if kind in [4,6,9,10,12] else (0 if day else 2) if kind in [1,8,14] else 3
    assert hit==[expected]
    checked+=1
# The current and forecast layers share physical weather art. Check every pair
# of provider observations in both modes, including contradictory weather data.
front=A.find("./Group[@name='SharedWeatherFront']")
assert front is not None
art=[ex(x) for x in front.findall('Condition')]
assert len(art)==4
current=A.find("./Condition/Compare[@expression='CurrentFront']/Group")
forecast=A.find("./Condition/Compare[@expression='ForecastFront']/Group")
for branch in (current,forecast):
 assert not any(q.find('Expressions/Expression').get('name').startswith('weather_')
                for q in branch.findall('Condition'))
observations=[(available,day,kind) for available in (False,True)
              for day in (False,True) for kind in range(-1,18)]
def expected(obs):
 available,day,kind=obs
 return 4 if not available or kind==0 else 1 if kind in [4,6,9,10,12] else (0 if day else 2) if kind in [1,8,14] else 3
for co in observations:
 for fo in observations:
  d=dict(zip(('WEATHER.IS_AVAILABLE','WEATHER.IS_DAY','WEATHER.CONDITION'),co))
  d.update(dict(zip(('WEATHER.HOURS.3.IS_AVAILABLE','WEATHER.HOURS.3.IS_DAY','WEATHER.HOURS.3.CONDITION'),fo)))
  for mode,obs in [('current',co),('forecast',fo)]:
   d['CONFIGURATION.weather_view']=mode
   hits=[i for i,v in enumerate(art) if v(d)]
   k=expected(obs)
   assert hits==([k] if k<4 else []),(d,hits)
   checked+=1
# Each original moving particle is present exactly once in the shared rain layer.
drops=[q for q in front.iter('Group') if q.get('name','').startswith('Drop_')]
assert {q.get('name') for q in drops}=={f'Drop_{i}' for i in range(172)}
assert len(drops)==172
# AOD cannot depend on sub-minute motion or forecast selector.
assert not any(x in E.tostring(B,encoding='unicode') for x in ['[MILLISECOND]','[SECOND_MILLISECOND]','[WEATHER.HOURS.3.','[CONFIGURATION.weather_view]'])
assert len(W.findall('.//ComplicationSlot'))==1
# Verify source-only XML is internally consistent even before assets regenerate.
for t in W.iter('Template'):
 for p in t.findall('Parameter'):
  assert not re.search(r'\+\s*"|"\s*\+',p.get('expression'))
for p in W.iter('PartImage'):
 r=p.find('Image').get('resource')
 if r.startswith('['):continue
 assert re.fullmatch('[a-z0-9_]+',r)
print(f'PASS {cases:,} active flip/pivot states; {checked:,} exact glyph and weather branch cases; ambient gating, native slots and typed templates.')
