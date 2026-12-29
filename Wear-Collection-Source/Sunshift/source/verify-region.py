#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent dated civil-clock and solar-reference fixtures."""
import sys,math,xml.etree.ElementTree as E
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from region_upgrade import CITIES
ROOT=Path(__file__).resolve().parents[2]
def mk(face):
 r=E.Element('WffContract',version='1')
 def scenario(name,zone,date,hour,mode,key,value):
  s=E.SubElement(r,'Scenario',id=name,mode=mode,date=date,time=hour,zone=zone)
  E.SubElement(s,'Set',name='CONFIGURATION.'+key,type='string',value=value)
  dt=datetime.fromisoformat(date+'T'+hour).replace(tzinfo=ZoneInfo(zone))
  return s,dt
 def ref(s,k,v,eps=.0001):E.SubElement(s,'Reference',name=k,equals=str(v),epsilon=str(eps))
 def visible(s,n,v):E.SubElement(s,'Visible',select=f"//Group[@name='{n}']",count=str(v))
 if face=='Duet':
  rows=[('Asia/Kathmandu','london','2026-12-29','00:01:00'),('Asia/Kolkata','tokyo','2026-06-01','12:27:00'),('UTC','london','2026-03-29','00:59:00'),('UTC','london','2026-03-29','01:01:00'),('Pacific/Auckland','new_york','2026-12-29','00:05:00'),('Asia/Almaty','london','2026-12-29','10:24:00'),('America/New_York','utc','2026-12-29','23:59:00'),('Asia/Tokyo','tokyo','2026-12-29','23:59:00')]
  for i,(z,p,d,h) in enumerate(rows):
   for mode in ['ACTIVE','AMBIENT']:
    s,t=scenario(f'duet-{i}-{mode}',z,d,h,mode,'peer_zone',p)
    remote=t.astimezone(ZoneInfo(CITIES[p][1] if p in CITIES else 'UTC'))
    ref(s,'duetPeerh',remote.hour);ref(s,'duetPeerm',remote.minute)
    visible(s,'Region_same_minutes',int(t.minute==remote.minute));visible(s,'Region_split_minutes',int(t.minute!=remote.minute))
 else:
  rows=[('Asia/Almaty','auto','2026-12-29','10:10:00'),('Europe/London','auto','2026-06-21','13:00:00'),('Asia/Kathmandu','auto','2026-06-21','13:00:00'),('America/New_York','delhi','2026-12-29','23:59:00'),('Pacific/Auckland','sydney','2026-06-21','00:01:00'),('UTC','reykjavik','2026-06-21','12:00:00'),('UTC','none','2026-12-29','10:10:00'),('Asia/Tokyo','sao_paulo','2026-12-29','00:01:00')]
  for i,(z,p,d,h) in enumerate(rows):
   for mode in ['ACTIVE','AMBIENT']:
    s,t=scenario(f'solar-{i}-{mode}',z,d,h,mode,'solar_location',p)
    city=next((k for k,v in CITIES.items() if v[1]==z),'none') if p=='auto' else p
    if city=='none':ref(s,'solarCity',0);ref(s,'elev',-90);continue
    _,zone,_,lat,lon=CITIES[city];local=t.astimezone(ZoneInfo(zone));minute=local.hour*60+local.minute;offset=local.utcoffset().total_seconds()/60
    gamma=math.tau*(local.timetuple().tm_yday-1+(minute-720)/1440)/365
    decl=.006918-.399912*math.cos(gamma)+.070257*math.sin(gamma)-.006758*math.cos(2*gamma)+.000907*math.sin(2*gamma)-.002697*math.cos(3*gamma)+.00148*math.sin(3*gamma)
    eq=229.18*(.000075+.001868*math.cos(gamma)-.032077*math.sin(gamma)-.014615*math.cos(2*gamma)-.040849*math.sin(2*gamma))
    ha=((minute+eq+4*lon-offset)%1440-720)/4
    elev=math.degrees(math.asin(max(-1,min(1,math.sin(math.radians(lat))*math.sin(decl)+math.cos(math.radians(lat))*math.cos(decl)*math.cos(math.radians(ha))))))
    ref(s,'solarCity',list(CITIES).index(city)+1);ref(s,'solar_day',local.timetuple().tm_yday);ref(s,'solar_minute',minute);ref(s,'solar_offset',offset);ref(s,'solar_lat',lat);ref(s,'solar_lon',lon);ref(s,'ha',ha,.01);ref(s,'elev',elev,.01)
 E.indent(r);E.ElementTree(r).write(ROOT/face/'source/region-contract.xml',encoding='utf-8',xml_declaration=True)
 print(face,len(r),sum(len(s)-1 for s in r))
mk(Path(__file__).resolve().parents[1].name)
