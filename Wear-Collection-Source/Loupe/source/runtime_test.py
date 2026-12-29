#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Test emitted Loupe WFF expressions against the original analytic layout.

This is independent source-model proof, not a Samsung runtime or a device render.
Node is used only by the host test to evaluate the emitted native expression
subset; it is not shipped in the APK. The fixture covers all 24h minute values,
both ends of each motion, 21 transition samples per minute, and the reported
16:33 failure minute. It also verifies all selected palette expressions.
"""
from pathlib import Path
import xml.etree.ElementTree as ET
import json,subprocess,sys,re
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'res/raw/watchface.xml'
root=ET.parse(p).getroot()
parents={c:e for e in root.iter() for c in e}
refs=[]
for r in root.iter('Reference'):
    owner=parents[r]
    trans=[x for x in owner.findall('Transform') if x.get('target')==r.get('source')]
    assert len(trans)==1,(r.attrib,len(trans))
    assert owner.tag=='PartDraw' and owner.get('width')=='2' and owner.get('height')=='2',(r.attrib,owner.attrib)
    refs.append([r.get('name'),trans[0].get('value')])
# No duplicate references or forward references.
seen=set()
for name,ex in refs:
    assert name not in seen
    assert set(re.findall(r'\[REFERENCE\.([\w_]+)\]',ex))<=seen,name
    seen.add(name)
assert len(refs)<=40, len(refs)
# Validate all authored color branches, tint masks, and every native option.
conf=root.find('./UserConfigurations/ListConfiguration[@id="palette"]')
assert [o.get('id') for o in conf]==['glacier','ivory','mono']
for c in root.findall('./UserConfigurations/ListConfiguration'):
    id=c.get('id'); options={o.get('id') for o in c}
    assert c.get('defaultValue') in options
    expr='\n'.join([e.get('value','') for e in root.iter('Transform')]+[e.text or '' for e in root.iter('Expression')])
    # 'none' is intentionally represented by absence of a branch, not no-op:
    # the corresponding group shows zero instruments when selected.
    assert all(f'[CONFIGURATION.{id}]' in expr and (o in ('none','glacier','sec_off') or '"'+o+'"' in expr) for o in options),(id,options)
# Always-on rendering only uses minute/hour resting references, never
# interactive seconds/millisecond carriers.
ambient=root.find('.//Group[@name="native_ambient"]')
assert ambient is not None
for e in ambient.iter():
    value=(e.text or '')+' '.join(e.attrib.values())
    assert not re.search(r'\[(?:SECOND(?:_Z)?|MILLISECOND|REFERENCE\.(?!ha\]|ma\]|live)[\w_]+)\]',value),value[:180]
motion=root.find('.//Group[@name="MotionLayout"]')
assert any(v.get('mode')=='AMBIENT' and v.get('target')=='alpha' and v.get('value')=='0' for v in motion.findall('Variant'))
for e in root.iter():
    targets=[t.get('target') for t in e.findall('Transform')]
    assert len(targets)==len(set(targets)),(e.tag,targets)
# Capture actual wide/native colors/health expressions for evaluating independently.
wide={e.get('name'):e.text for e in root.iter('Expression') if e.get('name','').startswith(('weatherwide','datewide'))}
colors=[e.get('value') for e in root.iter('Transform') if e.get('target') in ('color','tintColor') and '[CONFIGURATION.palette]' in e.get('value','') and 'HEART_RATE' not in e.get('value','')]
health=[e.get('value') for e in root.iter('Transform') if 'HEART_RATE' in e.get('value','') and e.get('target') in ('color','alpha','endAngle','x','y')]
# There must be no undocumented whole-image textLength probe.
assert not any('textLength([COMPLICATION.MONOCHROMATIC_IMAGE])' in (e.text or '') for e in root.iter('Expression'))
assert not any('[HEART_RATE]>0' in (e.get('value','')+e.get('expression','')) for e in root.iter())
print(f'Scene: {len(refs)} bounded carriers; {sum(1 for _ in root.iter("PartDraw"))} PartDraw; {sum(1 for _ in root.iter("Transform"))} transforms.')
js=r"""
const fs=require('fs'), {refs,wide,colors,health}=JSON.parse(fs.readFileSync(0,'utf8'));
const clamp=(x,a,b)=>Math.min(Number(b),Math.max(Number(a),Number(x)));
const rad=x=>x*Math.PI/180;
const gap=(a,b)=>Math.abs((a-b+900)%360-180);
const round=Math.round;
function compile(s) {
  const ex=s.replace(/\[([^\]]+)\]/g,(_,k)=>k.startsWith('REFERENCE.')?'r['+JSON.stringify(k.slice(10))+']':'d['+JSON.stringify(k)+']');
  return Function('r','d','clamp','rad','abs','sin','cos','pow','round','colorRgb','colorArgb','return ('+ex+')');
}
function ev(f,r,d) { return f(r,d,clamp,rad,Math.abs,Math.sin,Math.cos,Math.pow,round,(a,b,c)=>[255,a,b,c],(a,b,c,e)=>[a,b,c,e]);}
const compiled=refs.map(([name,expr])=>[name,compile(expr)]);
const cf=colors.map(compile);
const wf=Object.fromEntries(Object.entries(wide).map(([k,v])=>[k,compile(v)]));
const hf=health.map(compile);
function position(a,r){return [240+r*Math.sin(rad(a)),240-r*Math.cos(rad(a))]}
function layout(h,m) {
  let s=(m-h+360)%360, n=s<72?0:s<144?1:s<=216?2:s<=288?3:4, cells=[];
  for(let i=0;i<4;i++) {
    let a=(h+(i<n?s*(i+.5)/Math.max(n,1):s+(360-s)*(i-n+.5)/Math.max(4-n,1)))%360;
    let z=clamp(Math.min(68*Math.sin(rad(Math.min(gap(a,h),90)))-11,68*Math.sin(rad(Math.min(gap(a,m),90)))-7)/38,0,1);
    cells.push([a,z]);
  }
  const cost=j=>cells.reduce((a,[angle],i)=>a+gap(angle,(i-j)*90)**2,0);
  let j=0;
  for(let k=1;k<4;k++) if(cost(k)<cost(j)) j=k;
  return {j,cells:cells.slice(j).concat(cells.slice(0,j))};
}
function wideExpected(a,i,h,m,cs,weather){
  let safe=true;
  for(let j=0;j<4;j++) if(j!==i){
    const [b,z]=cs[j];
    if(weather){
      for(const [delta,r,margin] of [[-40,93,15],[39,93,15],[0,62,28],[-30,92,7],[-15,92,7],[0,92,7],[15,92,7],[30,92,7]])
        safe=safe && r*r+68*68-2*r*68*Math.cos(rad(a+delta-b)) > (margin+38*z+1)**2;
    } else {
      const [nx,ny]=position(b,68), [dx,dy]=position(a,72);
      safe=safe && Math.max(Math.abs(nx-dx)-51,0)**2+Math.max(Math.abs(ny-dy)-18,0)**2 > (38*z+1)**2;
    }
  }
  if(weather)return safe && gap(a,h)>48 && gap(a,m)>48 && gap(a,0)<12;
  return safe && gap(a,h)>=68 && gap(a,m)>=68 && gap(a,180)<14;
}
function val(d){let r={};for(const [n,f] of compiled){r[n]=ev(f,r,d);if(!Number.isFinite(r[n])||r[n]<-1e-8||r[n]>360+1e-8)throw Error(n+' out of bounds '+r[n])}return r}
function assert(v,msg){if(!v)throw Error(msg)}
function same(a,b,msg){assert(Math.abs(a-b)<1e-8,msg+': '+a+' vs '+b)}
function angleSame(a,b,msg){assert(gap(a,b)<1e-8,msg+': '+a+' vs '+b)}
const weather={"WEATHER.IS_AVAILABLE":true,"WEATHER.IS_ERROR":false,"WEATHER.DAY_TEMPERATURE_HIGH":8,"WEATHER.DAY_TEMPERATURE_LOW":-2,"WEATHER.TEMPERATURE":4};
let checks=0,wideChecks=0;
for(let time=0;time<1440;time++){
  const h=(Math.floor(time/60)%12)*30,m=(time%60)*6;
  const prev=(time+1439)%1440,oh=(Math.floor(prev/60)%12)*30,om=(prev%60)*6;
  const {cells:cs,j}=layout(h,m);
  const {cells:old,j:oj}=layout(oh,om);
  // 21 evenly spaced samples in 360ms, then an ordinary second and minute end.
  for(const [second,ms] of [...Array.from({length:21},(_,i)=>[0,i*18]),[1,0],[59,999]]){
    const d={HOUR_0_11:h/30,MINUTE:time%60,SECOND:second,MILLISECOND:ms,...weather};
    const r=val(d);same(r.livej,j,'live j @'+time);same(r.oldj,oj,'old j @'+time);
    const q=clamp(ms/360,0,1)**2*(3-2*clamp(ms/360,0,1)),mq=second===0?q:1;
    const hm=h-(1-mq)*(time%60===0?30:0),mm=m-(1-mq)*6;
    angleSame(r.hmove,hm,'hour transition');angleSame(r.mmove,mm,'minute transition');
    same(r.q,q,'second smoothing');same(r.mq,mq,'minute smoothing');
    angleSame(r.drum*6,(second-1+q)*6,'drum angular equivalence');
    const angles=cs.map(([a],i)=>(a+((old[i][0]-a+900)%360-180)*(1-mq)+360)%360);
    for(let i=0;i<4;i++) {
      same(r['livesize'+i],cs[i][1],'rest size');angleSame(r['liveangle'+i],cs[i][0],'rest angle');
      same(r['oldsize'+i],old[i][1],'old size');angleSame(r['oldangle'+i],old[i][0],'old angle');
      const a=angles[i];angleSame(r['movingangle'+i],a,'moving angle');
      const terms=[cs[i][1]+(old[i][1]-cs[i][1])*(1-mq),(68*Math.sin(rad(Math.min(gap(a,hm),90)))-11)/38,(68*Math.sin(rad(Math.min(gap(a,mm),90)))-7)/38];
      for(let k=0;k<4;k++)if(i!==k)terms.push((68*Math.sin(rad(gap(a,angles[k])/2))-1)/38);
      same(r['movingsize'+i],clamp(Math.min(...terms),0,1),'moving size');
      if(ms===360 && second===0) {
        d['CONFIGURATION.instrument'+(i+1)]='weather';
        assert(!!ev(wf['weatherwide'+i],r,d)===wideExpected(cs[i][0],i,h,m,cs,true),'wide weather @'+time);
        d['CONFIGURATION.instrument'+(i+1)]='date';
        assert(!!ev(wf['datewide'+i],r,d)===wideExpected(cs[i][0],i,h,m,cs,false),'wide date @'+time);
        wideChecks+=2;
      }
      checks+=6;
    }
  }
}
const sourceColors={
  glacier:['F0F4FF','B6E7FF','B6B3FF','8394CC','333954','BCC6E7','9296AA','8282BB','616E9A','617690','4F597E','9BA9D7','B3B1FC','B4E4FD'],
  ivory:['FFF6E4','FFE4AC','BADEFF','A69FB9','383344','D4CCCF','9C9494','869AB4','787288','7E7168','5E596D','BAB2C2','B9DAFB','FBE1AD'],
  mono:['FFFFFF','F1F5FF','D3D7E5','9BA3B4','343944','CFD3DB','9A9CA2','9398A5','707685','767B85','585E6B','B1B7C4','D0D4E2','EEF2FC']
};
for(const palette of Object.keys(sourceColors)){
 const observed=new Set();
 for(const f of cf){
  const v=ev(f,{},{"CONFIGURATION.palette":palette});
  assert(Array.isArray(v)&&v.length===4&&v.every(x=>Number.isInteger(x)&&x>=0&&x<=255),'invalid palette color');
  observed.add(v.slice(1).map(v=>v.toString(16).padStart(2,'0')).join('').toUpperCase());
 }
 assert([...observed].every(c=>sourceColors[palette].includes(c)),'palette source color changed');
 assert(sourceColors[palette].every(c=>observed.has(c)),'palette role missing');
}
// The real system documents HEART_RATE as either Float or String. Every
// authored health geometry/color expression must yield exactly the same result
// for matching numeric/string data; a missing value of zero is safe.
for(const f of hf){
  const d={"CONFIGURATION.palette":"glacier","HEART_RATE":72};
  const a=ev(f,{},d);d.HEART_RATE="72";const b=ev(f,{},d);
  assert(JSON.stringify(a)===JSON.stringify(b),'heart rate type mismatch');
  d.HEART_RATE=0; const missing=ev(f,{},d);
  assert(Array.isArray(missing)||Number.isFinite(missing),'missing HR transform invalid');
}
const r=val({HOUR_0_11:4,MINUTE:33,SECOND:0,MILLISECOND:360});
console.log('PASS all 1440 minute states, 23 samples per minute; '+checks+' native layout values, '+wideChecks+' wide eligibility checks; reported 16:33 final instrument angles '+[0,1,2,3].map(i=>r['movingangle'+i]).join(', '));
console.log('PASS '+cf.length+' exact native color expressions across all 3 presets; '+hf.length+' health transforms equal for Float/String and safe at zero');
"""
subprocess.run(['node','-e',js],input=json.dumps(dict(refs=refs,wide=wide,colors=colors,health=health)).encode(),check=True)
