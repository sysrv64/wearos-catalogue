#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check actual emitted native route math, provider scope and bounded motion."""
from pathlib import Path
import xml.etree.ElementTree as E
import json, subprocess, re
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
xml=ROOT/'res/raw/watchface.xml'
tree=E.parse(xml)
r=tree.getroot()
slot=r.find(".//ComplicationSlot[@slotId='0']")
assert slot is not None and slot.get('displayName')=='live_waymark_route'
assert slot.get('supportedTypes')=='RANGED_VALUE EMPTY'
policy=slot.find('DefaultProviderPolicy').attrib
assert policy=={'defaultSystemProvider':'EMPTY','defaultSystemProviderType':'EMPTY',
    'primaryProvider':'studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.WaymarkRouteDataSource',
    'primaryProviderType':'RANGED_VALUE'}
gate=slot.find('./Complication/Condition/Expressions/Expression').text
assert gate and 'WM2' in gate and '1439' in gate
templates=[]
for t in slot.iter('Template'):
    f=t.text or ''
    pars=[x.get('expression') for x in t.findall('Parameter')]
    if 'GO NOW' in ''.join(pars) or 'Appointment' in f or f in ('%sm','%s%sm'):
        templates.append([f,pars])
# All actual modes carry the same route labels; deduplicate only identical expressions.
unique=list({(f,tuple(p)) for f,p in templates})
assert len(unique)==4,unique
assert len(r.findall('.//ComplicationSlot'))==7
text=xml.read_text()
for forbidden in ('[MILLISECOND]','[SECOND_MILLISECOND]','Maple Hall','Riverside','6458','1781'):
    assert forbidden not in text,forbidden
assert r.find(".//Reference[@name='route_visible']").get('defaultValue')=='0'
assert all(a.get('fps')=='15' and float(a.get('duration'))<=.3 for a in r.iter('Animation'))
assert all(t.get('target') not in ('alpha',) or '[SECOND]' not in t.get('value','') for t in r.iter('Transform'))
program=r"""
const assert=require('node:assert/strict');
const [gate,templates]=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const data={};
function clamp(x,a,b){x=Number(x);return Number.isFinite(x)?Math.max(a,Math.min(x,b)):NaN}
function numberFormat(pattern,x){return String(Math.round(Number(x))).padStart(pattern.length,'0')}
const subText=(s,a,b)=>String(s).slice(a,b),textLength=s=>String(s).length,floor=Math.floor,max=Math.max,abs=Math.abs;
const compile=e=>new Function('d','clamp','numberFormat','subText','textLength','floor','max','abs',
  'return ('+e.replace(/\[([^\]]+)\]/g,(_,v)=>'d['+JSON.stringify(v)+']')+')');
const evaluate=(f,d)=>f(d,clamp,numberFormat,subText,textLength,floor,max,abs);
const checkGate=compile(gate);
const labels=templates.map(([fmt,ps])=>[fmt,ps.map(compile)]);
const dataAt=(now,e,a,title='WM2',min=0,max=1439,h24=true)=>({
  HOUR_0_23:Math.floor(now/60),MINUTE:now%60,IS_24_HOUR_MODE:h24,
  'COMPLICATION.RANGED_VALUE_MIN':min,'COMPLICATION.RANGED_VALUE_MAX':max,
  'COMPLICATION.RANGED_VALUE_VALUE':e,'COMPLICATION.TEXT':a,'COMPLICATION.TITLE':title
});
const fmt=(m,h24)=>{m=(m%1440+1440)%1440;let h=Math.floor(m/60);if(!h24)h=h%12||12;
 return String(h).padStart(2,'0')+':'+String(m%60).padStart(2,'0')};
let states=0;
for(let now=0;now<1440;now+=7)for(const left of [1,5,20,45,59,120])for(const walk of [1,5,20,45,59,120])for(const h24 of [true,false]){
 const event=(now+left)%1440,arrival=(now+walk)%1440,d=dataAt(now,event,String(arrival),'WM2',0,1439,h24);
 assert.equal(evaluate(checkGate,d),true);
 const spare=left-walk;
 const expected=[walk+'m',(spare>0?'+':spare<0?'−':'')+Math.abs(spare)+'m',
  spare===0?'GO NOW':(spare<0?'ETA '+fmt(now+walk,h24):'LEAVE '+fmt(now+spare,h24)),
  fmt(event,h24)+' · Appointment'];
 const got=labels.map(([f,ps])=>{let i=0;return f.replaceAll('%s',()=>String(evaluate(ps[i++],d)))});
 assert.deepEqual(got.sort(),expected.sort(),JSON.stringify({now,left,walk,h24,got,expected}));states++;
}
for(const bad of [
 dataAt(0,20,'NaN'),dataAt(0,20,''),dataAt(0,20,'9999'),dataAt(0,20,'-1'),
 dataAt(0,20,'001'),dataAt(0,20,'2.5'),dataAt(0,20,'7','OTHER'),
 dataAt(0,20,'7','WM2',0,100),dataAt(0,20.5,'7'),dataAt(0,0,'7'),dataAt(0,20,'0')]){
 assert.equal(evaluate(checkGate,bad),false,JSON.stringify(bad));states++;
}
console.log('PASS '+states+' actual emitted route states: early/due/late, midnight, 12/24h and malformed inputs.');
"""
subprocess.run(['node','-e',program],input=json.dumps([gate,unique],ensure_ascii=False).encode(),check=True)
print("PASS source contract: typed provider, 7 slots, no millisecond source, 15-fps native animation only.")
