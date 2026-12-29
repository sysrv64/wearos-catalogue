#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile selectable IANA reference zones into resource-only WFF4.
No geolocation permission or hard-coded local timezone.
"""
import copy,json,sys,xml.etree.ElementTree as E
from pathlib import Path
CITIES={
 'london':('London','Europe/London','LON',51.507,-.128),
 'berlin':('Berlin','Europe/Berlin','BER',52.52,13.405),
 'new_york':('New York','America/New_York','NYC',40.713,-74.006),
 'los_angeles':('Los Angeles','America/Los_Angeles','LAX',34.052,-118.244),
 'almaty':('Almaty','Asia/Almaty','ALA',43.24,76.89),
 'dubai':('Dubai','Asia/Dubai','DXB',25.205,55.27),
 'delhi':('Delhi','Asia/Kolkata','DEL',28.614,77.209),
 'tokyo':('Tokyo','Asia/Tokyo','TYO',35.677,139.65),
 'sydney':('Sydney','Australia/Sydney','SYD',-33.869,151.209),
 'cape_town':('Cape Town','Africa/Johannesburg','CPT',-33.925,18.424),
 'sao_paulo':('São Paulo','America/Sao_Paulo','SAO',-23.55,-46.633),
 'reykjavik':('Reykjavik','Atlantic/Reykjavik','REK',64.147,-21.94),
}
def N(p,t,**kw):return E.SubElement(p,t,{k:str(v) for k,v in kw.items()})
def G(p,n):return N(p,'Group',name=n,x=0,y=0,width=480,height=480)
def X(p,t,v):return N(p,'Transform',target=t,value=v)
def R(n):return '[REFERENCE.'+n+']'
def ref(p,n,v,default=0):
 q=N(p,'PartDraw',x=0,y=0,width=480,height=480)
 l=N(q,'Line',startX=0,startY=0,endX=0,endY=0)
 N(l,'Stroke',color='#00000000',thickness=1,cap='BUTT');X(l,'startX',v);N(l,'Reference',name=n,source='startX',defaultValue=default)
def setting(root,key,title,options,default):
 configs=root.find('UserConfigurations')
 if configs.find(f"./ListConfiguration[@id='{key}']") is not None:return
 c=N(configs,'ListConfiguration',id=key,displayName='region_'+key,defaultValue=default)
 for name,label in options:N(c,'ListOption',id=name,displayName='region_'+key+'_'+name)
def option_rows(key,options,default,title):
 return {'id':key,'label':title,'type':'ListConfiguration','default':default,'options':[{'id':n,'label':l} for n,l in options]}
def attrs(root,key,replace):
 for e in root.iter():
  for a,v in list(e.attrib.items()):
   if a in ('expression','value'):e.set(a,replace(v))
  if e.tag=='Expression' and e.text:e.text=replace(e.text)
def choose(key,pairs,fallback):
 return ''.join(f'{key}=={json.dumps(k)}?{v}:' for k,v in pairs)+fallback
def map_zone(scene,prefix,zone,values):
 g=E.Element('Group',name='Region_'+prefix,x='0',y='0',width='480',height='480')
 N(g,'Localization',timeZone=zone,calendar='GREGORIAN')
 for suffix,expression in values:ref(g,prefix+suffix,expression)
 scene.insert(0,g)
def text(p,name,x,y,w,h,size,col,expr):
 q=N(p,'PartText',name=name,x=x,y=y,width=w,height=h)
 t=N(q,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE');f=N(t,'Font',family='SYNC_TO_DEVICE',size=size,color=col)
 tp=N(f,'Template');tp.text='%s';N(tp,'Parameter',expression=expr);return q
def branch(p,name,expr):
 c=N(p,'Condition');N(N(c,'Expressions'),'Expression',name=name).text=expr
 return G(N(c,'Compare',expression=name),'Region_'+name)
def replace_label(p,key,exp):
 for container in list(p.iter()):
  for q in list(container):
   if q.tag!='PartImage' or q.find(f"./Image[@resource='{key}']") is None:continue
   color=q.get('tintColor','#FFF4E2')
   v=text(container,'RegionLabel',q.get('x'),q.get('y'),q.get('width'),q.get('height'),21,color,exp)
   f=v.find('./Text/Font')
   for t in q.findall("./Transform[@target='tintColor']"):X(f,'color',t.get('value'))
   index=list(container).index(q);container.remove(q);container.remove(v);container.insert(index,v)
def duet(root):
 opts=[(k,v[0]) for k,v in CITIES.items()]+[('utc','UTC')]
 setting(root,'peer_zone','Other clock',opts,'london')
 scene=root.find('Scene')
 clock=[('h','[HOUR_0_23]'),('m','[MINUTE]')]
 for key,(_,zone,*_) in CITIES.items():map_zone(scene,'duet_'+key,zone,clock)
 map_zone(scene,'duet_utc','UTC',clock)
 bank=E.Element('Group',name='DuetZoneSelection',x='0',y='0',width='480',height='480')
 key='[CONFIGURATION.peer_zone]'
 for s in ('h','m'):ref(bank,'duetPeer'+s,choose(key,[(k,R('duet_'+k+s)) for k,_ in opts],R('duet_london'+s)))
 scene.insert(len(opts),bank)
 label=choose(key,[(k,json.dumps(CITIES[k][2] if k in CITIES else 'UTC')) for k,_ in opts],'"LON"')
 for g in list(root.iter('Group')):
  n=g.get('name','')
  if n not in ('lon_time','ala_time','shared_minutes'):continue
  loc=g.find('Localization')
  if loc is not None:loc.attrib.pop('timeZone',None)
  if n=='lon_time':
   attrs(g,None,lambda v:v.replace('[HOUR_0_23]',R('duetPeerh')).replace('[HOUR_1_12]',f'(({R("duetPeerh")}+11)%12+1)').replace('[AMPM_STATE]',f'floor({R("duetPeerh")}/12)').replace('[MINUTE_Z]',f'numberFormat("00",{R("duetPeerm")})'))
   replace_label(g,'label_lon',label)
  elif n=='ala_time':replace_label(g,'label_ala','"LOC"')
  else:
   # Shared glyph only if both minutes are equal. For fractional offsets,
   # render each minute beside its own hour, never the wrong time.
   c=g.find('Condition');p=E.Element('Group',name='SharedMinuteGlyph',x='0',y='0',width='480',height='480')
   if c is not None:g.remove(c);p.append(c)
   same=branch(g,'same_minutes',f'{R("duetPeerm")}==[MINUTE]');same.append(p)
   split=branch(g,'split_minutes',f'{R("duetPeerm")}!=[MINUTE]')
   # Existing upper/lower hour rows meet in the 156..324px minute column.
   old=next((e for e in p.iter('PartImage') if e.get('tintColor','').startswith('#')),None);color=old.get('tintColor','#FFF4E2') if old is not None else '#FFF4E2'
   for idx,(y,ex) in enumerate([(157,f'numberFormat("00",{R("duetPeerm")})'),(246,'[MINUTE_Z]')]):
    t=text(split,'SplitMinute'+str(idx),264,y,164,80,64,color,ex)
    if old is not None:
     for xf in old.findall("./Transform[@target='tintColor']"):X(t.find('./Text/Font'),'color',xf.get('value'))
 return 'peer_zone',opts,'london','Other clock'
def sunshift(root):
 opts=[('auto','Automatic reference city'),('none','No solar location')]+[(k,v[0]) for k,v in CITIES.items()]
 setting(root,'solar_location','Solar reference city',opts,'auto')
 scene=root.find('Scene');solar=next(g for g in scene.findall('Group') if g.get('name') in ('AlmatySolarModel','SolarModel'))
 key='[CONFIGURATION.solar_location]'
 # Auto only maps explicit IANA zones to labelled representative city, not
 # a false claim that the watch knows the user's precise coordinates.
 bank=E.Element('Group',name='SolarZoneSelection',x='0',y='0',width='480',height='480')
 auto=choose('[TIMEZONE_ID]',[(v[1],i+1) for i,v in enumerate(CITIES.values())],'0')
 manual=choose(key,[(k,i+1) for i,k in enumerate(CITIES)],'0')
 ref(bank,'solarCity',f'{key}=="auto"?({auto}):({manual})')
 vals=[('day','[DAY_OF_YEAR]'),('minute','[HOUR_0_23]*60+[MINUTE]'),('offset','[TIMEZONE_OFFSET_MINUTES_DST]')]
 for k,v in CITIES.items():map_zone(scene,'sun_'+k,v[1],vals)
 scene.insert(len(CITIES),bank)
 def by_index(values,fallback):
  return ''.join(f'{R("solarCity")}=={i+1}?{v}:' for i,v in enumerate(values))+str(fallback)
 for n,fallback in [('day','[DAY_OF_YEAR]'),('minute','[HOUR_0_23]*60+[MINUTE]'),('offset','[TIMEZONE_OFFSET_MINUTES_DST]')]:
  ref(bank,'solar_'+n,by_index([R('sun_'+k+n) for k in CITIES],fallback))
 ref(bank,'solar_lat',by_index([v[3] for v in CITIES.values()],0))
 ref(bank,'solar_lon',by_index([v[4] for v in CITIES.values()],0))
 ref(bank,'solarCorrection',f'4*{R("solar_lon")}-{R("solar_offset")}')
 solar.set('name','SolarModel')
 loc=solar.find('Localization')
 if loc is not None:loc.attrib.pop('timeZone',None)
 for q in list(solar.iter('Line')):
  f=q.find('Reference');tr=q.find("Transform[@target='startX']")
  if f is None or tr is None:continue
  n=f.get('name');v=tr.get('value')
  v=v.replace('[DAY_OF_YEAR]',R('solar_day')).replace('[HOUR_0_23]*60+[MINUTE]',R('solar_minute')).replace('43.24',R('solar_lat')).replace('7.56',R('solarCorrection'))
  if n=='ha':v=f'(({R("solar_minute")}+{R("eq")}+{R("solarCorrection")}+1440)%1440-720)/4'
  if n=='elev':v=f'{R("solarCity")}==0?-90:({v})'
  if n=='azbase':v=v.replace('(cos(rad([REFERENCE.elev]))*cos(rad([REFERENCE.solar_lat])))','clamp(cos(rad([REFERENCE.elev]))*cos(rad([REFERENCE.solar_lat])),0.000001,1)')
  if n=='set':
   cos=f'(sin(rad(-0.833))-sin(rad({R("solar_lat")}))*sin(rad({R("decl")})))/(cos(rad({R("solar_lat")}))*cos(rad({R("decl")})))'
   # Calculate no-sunset polar states explicitly, not a fake 00:00.
   # This ref must precede the set ref and not depend on it.
   temp=E.Element('Group',name='unused');ref(temp,'solarSetCos',cos);parent=next(p for p in solar if q in list(p));solar.insert(list(solar).index(parent),temp[0])
   v=f'((round(720-{R("solarCorrection")}-{R("eq")}+4*deg(acos(clamp({R("solarSetCos")},-1,1))))+1440)%1440)'
  tr.set('value',v)
 # Hide altitude when location is unknown; the existing night material
 # and clock remain usable. Replace sunset template with honest text.
 abbr=by_index([json.dumps(v[2]) for v in CITIES.values()],'"SET CITY"')
 for e in root.iter('Expression'):
  if e.get('name')=='solar_altitude':e.text=f'({e.text})&&{R("solarCity")}>0'
 format_sunset(root,abbr)
 # Hide icon in unconfigured state; the small SET CITY text stays.
 return 'solar_location',opts,'auto','Solar reference city'
def format_sunset(root,abbr):
 parents={c:p for p in root.iter() for c in p}
 for t in list(root.iter('Template')):
  params=t.findall('Parameter')
  if not any('[REFERENCE.set]' in p.get('expression','') for p in params):continue
  # If already upgraded, skip multi-parameter region title.
  if len(params)==3 and t.text=='%s %s:%s':continue
  part=parents[parents[parents[t]]]
  if part.tag!='PartText':continue
  parent=parents[part];idx=list(parent).index(part)
  valid=copy.deepcopy(part);empty=copy.deepcopy(part)
  a=valid.find('./Text/Font/Template');a.clear();a.text='%s %s:%s'
  for ex in [abbr,f'numberFormat("00",floor({R("set")}/60))',f'numberFormat("00",{R("set")}%60)']:N(a,'Parameter',expression=ex)
  b=empty.find('./Text/Font/Template');b.clear();b.text='%s';N(b,'Parameter',expression=f'{R("solarCity")}==0?"SET CITY":"NO SUNSET"')
  valid.find('./Text/Font').set('size','21');empty.find('./Text/Font').set('size','21')
  c=E.Element('Condition');N(N(c,'Expressions'),'Expression',name='solar_event_valid').text=f'{R("solarCity")}>0&&abs({R("solarSetCos")})<=1'
  N(c,'Compare',expression='solar_event_valid').append(valid);N(c,'Default').append(empty)
  parent.remove(part);parent.insert(idx,c)
def upgrade(path,kind):
 path=Path(path);root=E.parse(path).getroot()
 config=root.find('UserConfigurations')
 k='peer_zone' if kind=='Duet' else 'solar_location'
 if config.find(f"./ListConfiguration[@id='{k}']") is not None:return
 key,opts,default,title=(duet if kind=='Duet' else sunshift)(root)
 E.indent(root);E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
 # When operating on a full face tree, keep labels and metadata synchronized.
 face=path.parents[2];strings=face/'res/values/strings.xml'
 if strings.is_file():
  r=E.parse(strings).getroot();values={'region_'+key:title,**{'region_'+key+'_'+k:v for k,v in opts}}
  if kind=='Duet':values.update(spoken_lon='Other city %1$s:%2$s',spoken_ala='Local time %1$s:%2$s')
  for name,val in values.items():
   e=r.find(f"./string[@name='{name}']")
   if e is None:e=N(r,'string',name=name)
   e.text=val
  E.indent(r);E.ElementTree(r).write(strings,encoding='utf-8',xml_declaration=True)
 meta=face/'face.json'
 if meta.is_file():
  j=json.loads(meta.read_text());settings=j['editor']['settings'];settings[:]=[s for s in settings if s['id']!=key];settings.append(option_rows(key,opts,default,title));j['files']['region_source']='source/region_upgrade.py'
  if kind=='Duet':
   j.update(description='Two independent real clocks: local watch time and a selectable IANA zone. Minutes are shared only when they agree.',how_to_read='Read the upper remote hour and lower local hour. Fractional timezone offsets split the minute column into matching rows.',motion='Both clocks follow real civil time, including DST; a shared minute column splits when offsets differ.')
  else:
   j.update(description='A solar-lit analog face using a labelled selectable reference city. Automatic mode chooses a known representative IANA city, not GPS.',how_to_read='Read local watch time; solar elevation and sunset are approximate and explicitly refer to the selected city. Choose a city if automatic mode cannot identify one.')
  meta.write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':upgrade(sys.argv[1],sys.argv[2])
