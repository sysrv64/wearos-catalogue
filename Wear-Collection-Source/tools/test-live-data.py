#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check actual emitted WFF expressions, not the device or synthetic preview.

SourceType permits HEART_RATE as Float or String. Numeric normalization must
precede comparisons/arithmetic. Turnpoint and Loupe intentionally show -- for
missing OR stale weather (their documented safety policy). Test the complete
actual native Template with all its Parameters, not one fragment in isolation.
These restricted host expression tests use Node.
"""
import json
import re
import subprocess
import xml.etree.ElementTree as E
from pathlib import Path

root=Path(__file__).resolve().parents[1]
faces=['Daylight','Sling','Folio','Orbit','Turnpoint','Loupe']
checks=[]
for face in faces:
    xml=E.parse(root/face/'res/raw/watchface.xml')
    vals=[(e.tag,e.get('expression') or e.get('value') or e.text or '') for e in xml.iter()]
    heart=[(tag,v) for tag,v in vals if '[HEART_RATE]' in v]
    assert heart,face
    assert all(not re.search(r'(?<!clamp\()\[HEART_RATE\]',v) for _,v in heart),face
    readings={v for tag,v in heart if tag=='Parameter'}
    assert readings,face
    checks.extend((face,'heart',v) for v in readings)
    if face=='Turnpoint':
        geometry={v for tag,v in heart if tag=='Transform'}
        assert geometry,face
        checks.extend((face,'geometry',v) for v in geometry)
    if face in ('Turnpoint','Loupe'):
        weather=set()
        for tpl in xml.iter('Template'):
            params=tuple(p.get('expression','') for p in tpl.findall('Parameter'))
            if any('[WEATHER.TEMPERATURE]' in v for v in params):
                # Each emitted WFF parameter is a real string fragment; include
                # its literal %s template so degree markers can't be invented or lost.
                weather.add(((tpl.text or '').strip(),params))
        assert weather,face
        checks.extend((face,'weather',[fmt,list(params)]) for fmt,params in sorted(weather))
    if face=='Loupe':
        guards=[e.text for e in xml.iter('Expression') if e.get('name','').startswith('weatherwide')]
        assert len(guards)==4 and all('![WEATHER.IS_ERROR]' in v for v in guards)
        # Every stale wide case is replaced with the compact instrument branch.
        assert len([e.text for e in xml.iter('Expression') if e.get('name','').startswith('compact') and '![WEATHER.IS_ERROR]' in (e.text or '')])==4

JS=r'''
const checks=JSON.parse(require('fs').readFileSync(0,'utf8'));
const clamp=(n,a,b)=>Math.min(Math.max(Number(n),Number(a)),Number(b));
const numberFormat=(f,n)=>{if(!['0','0°'].includes(f))throw Error('Unexpected WFF numeric format '+f);return String(Math.round(Number(n)))+(f==='0°'?'°':'')};
const rad=n=>n*Math.PI/180;
const allowed=['clamp','numberFormat','round','colorRgb','sin','cos','rad'];
const funcs={clamp,numberFormat,round:Math.round,colorRgb:(r,g,b)=>[r,g,b],sin:Math.sin,cos:Math.cos,rad};
const assert=require('node:assert/strict');
let states=0;
function compile(face,expr){
 const stripped=expr.replace(/\[(?:HEART_RATE|WEATHER\.(?:TEMPERATURE|IS_AVAILABLE|IS_ERROR))\]/g,'0').replace(/"(?:0°?|--|°|!)?"/g,'0').replace(new RegExp('\\b(?:'+allowed.join('|')+')\\b','g'),'');
 assert(/^[0-9\s\.+*\-/%?=<>!:&|(),]*$/.test(stripped),face+':unexpected test expression '+expr.slice(0,120));
 const f=new Function('d',...allowed,'return ('+expr.replace(/\[([^\]]+)\]/g,(_,id)=>'d['+JSON.stringify(id)+']')+')');
 return d=>f(d,...allowed.map(x=>funcs[x]));
}
for(const [face,kind,expression] of checks){
 if(kind==='weather'){
  const [fmt,params]=expression;
  assert(/^((%s)+)$/.test(fmt) && fmt.match(/%s/g).length===params.length,face+' unsupported weather template '+fmt);
  const parts=params.map(e=>compile(face,e));
  for(const v of [-15,0,24,100])for(const a of [false,true])for(const e of [false,true]){
   const d={'WEATHER.TEMPERATURE':v,'WEATHER.IS_AVAILABLE':a,'WEATHER.IS_ERROR':e};
   let i=0; const reading=fmt.replace(/%s/g,()=>String(parts[i++](d)));
   assert.equal(reading,a&&!e?String(v)+'°':'--',face+' weather availability='+a+' stale='+e);
   states++;
  }
 }else{
  const run=compile(face,expression);
  for(const v of [0,39,40,41,72,76.8,149,150,240]){
   const numeric=run({HEART_RATE:v}),string=run({HEART_RATE:String(v)});
   assert.deepEqual(numeric,string,face+' '+kind+' '+v);
   if(kind==='heart')assert.equal(numeric,v===0?'--':String(Math.round(v)),face);
   else assert(Array.isArray(numeric)||Number.isFinite(numeric),face);
   states++;
  }
 }
}
console.log('PASS '+states+' actual WFF live data expression states, Float/String parity and actual complete weather templates and stale fallback.');
'''
subprocess.run(['node','-e',JS],input=json.dumps(checks).encode(),check=True)

# Real companion expressions: evaluate every authored fold step and every
# progress endpoint, including hour-boundary and out-of-range clamp behavior.
live_checks=[]
for face in ('Passage','Turnpoint','Pli'):
    r=E.parse(root/face/'res/raw/watchface.xml')
    live=r.find(".//ComplicationSlot[@slotId='2']/Complication[@type='RANGED_VALUE']")
    assert live is not None
    if face=='Pli':
        alphas={e.get('value') for e in live.iter('Transform') if e.get('target')=='alpha' and '[COMPLICATION.RANGED_VALUE_VALUE]' in e.get('value','')}
        assert len(alphas)==60, f'{face}: every original fold must be driven by deadline'
        live_checks.append((face,sorted(alphas)))
    else:
        endpoints={e.get('value') for e in live.iter('Transform') if e.get('target') in ('endX','endAngle') and '[COMPLICATION.RANGED_VALUE_VALUE]' in e.get('value','')}
        assert len(endpoints)==1, face
        live_checks.append((face,list(endpoints)))
script=r"""
const tests=JSON.parse(require('fs').readFileSync(0,'utf8'));
function clamp(v,min,max){return Math.min(max,Math.max(min,v))}
function evalWff(s,v,m){
  s=s.replaceAll('[COMPLICATION.RANGED_VALUE_VALUE]','v').replaceAll('[MINUTE]','m');
  return new Function('v','m','clamp','ceil','return '+s)(v,m,clamp,Math.ceil);
}
let count=0;
for(const [face,exprs] of tests){
 if(face==='Pli'){
  for(let m=0;m<60;m++) for(const secs of [-100,0,1,59,60,61,1799,1800,3599,3600,4000]){
   const visible=exprs.map(e=>evalWff(e,secs,m)).filter(v=>v===255).length;
   if(visible!==Math.ceil(clamp(secs,0,3600)/60))throw Error('Deadline rim '+m+' '+secs+': '+visible);
   count++;
  }
 } else {
  const expr=exprs[0];
  for(let v=-1;v<=101;v++){
   const t=evalWff(expr,v,0);
   const expected=face==='Passage'?96+288*clamp(v/100,0,1):-90+359.99*clamp(v/100,0,1);
   if(Math.abs(t-expected)>1e-5)throw Error(face+' progress '+v);
   count++;
  }
 }
}
console.log('PASS '+count+' actual dedicated phone progress/deadline scene states');
"""
subprocess.run(['node','-e',script],input=json.dumps(live_checks).encode(),check=True)
