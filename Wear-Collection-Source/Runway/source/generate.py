#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile Runway source-derived geometry into native WFF clock, interval, AOD."""
import xml.etree.ElementTree as E
import json, math
from pathlib import Path
from datetime import datetime,timedelta
P=Path(__file__).resolve().parents[1]
bounds=json.loads((P/'source/road-bounds.json').read_text())
def N(p,t,**kw):return E.SubElement(p,t,{k:str(v) for k,v in kw.items()})
def G(p,n,**kw):return N(p,'Group',name=n,x=0,y=0,width=480,height=480,**kw)
def X(p,t,v):return N(p,'Transform',target=t,value=v)
def variant(p,a):N(p,'Variant',mode='AMBIENT',target='alpha',value=a)
def img(p,name,res,x,y,w,h,tint=None):
    a=N(p,'PartImage',name=name,x=x,y=y,width=w,height=h,**({'tintColor':tint} if tint else {}));N(a,'Image',resource=res);return a
# Expand small phase expressions directly so all WFF2–5 schema versions can use them.
refs={}
def ref(p,n,v):refs[n]=v
def R(n):return "("+refs[n]+")"
def canonical_frame(f):return f-90 if 95<=f<=117 else f
def ramp(e,a,b):
    q=f"clamp(({e}-{a})/({b-a}),0,1)"
    return f"({q}*{q}*(3-2*{q}))"
def select_tree(p,name,key,values,x,y,w,h,tint=None):
    # Balanced binary dispatch avoids linear sibling scans on every tick.
    g=G(p,name)
    def build(parent,lo,hi):
        if hi-lo==1:
            _,res=values[lo]
            img(parent,'Mask',res,x,y,w,h,tint);return
        mid=(lo+hi)//2
        c=N(parent,'Condition');e=N(c,'Expressions')
        N(e,'Expression',name='lt').text=f'({key}) < {values[mid][0]}'
        build(N(c,'Compare',expression='lt'),lo,mid)
        build(N(c,'Default'),mid,hi)
    build(g,0,len(values))
    return g
def select(p,name,key,values,x,y,w,h,tint=None):
    return select_tree(p,name,key,values,x,y,w,h,tint)
def color(i):return f'[CONFIGURATION.palette.{i}]'
def dots(p,tint):
    for i,y in enumerate([173,217]):N(N(N(p,'PartDraw',name='Colon'+str(i),x=233,y=y,width=14,height=14),'Ellipse',x=0,y=0,width=14,height=14),'Fill',color=tint)
def digits(p,a):
    g=G(p,'Clock')
    for i,x in enumerate([101,186,294,379]):
        key='[HOUR_0_23]' if i<2 else '[MINUTE]';k=f'floor({key}/10)' if i%2==0 else f'{key}%10';upper=[2,9,5,9][i]
        select(g,['HourTens','HourOnes','MinuteTens','MinuteOnes'][i],k,[(j,f'runway_num_{a}_{int(i in [1,2])}_{j}') for j in range(upper+1)],x-48,97,96,210,color(a))
w=E.Element('WatchFace',width='480',height='480');N(w,'Metadata',key='CLOCK_TYPE',value='DIGITAL');N(w,'Metadata',key='PREVIEW_TIME',value='09:27:53')
palettes=[('original','#F5FFEC #AAB9B4 #819279 #8C9A8B'),('frost','#EDF5FF #AEBEDF #8AA0B3 #8E9BAB'),('warm','#FFF1D9 #D0BD9F #99856B #B4A68B'),('mono','#F5F5F5 #B0B0B0 #8E8E8E #909090')]
palettes.extend([
    ('sage', '#F4FAE7 #B7CAB0 #869D7E #A0AC90'),
    ('rose', '#FFF0F6 #C7A8B7 #A38295 #B49AAA'),
    ('ocean', '#E9FBFF #A9D0DB #779EAE #8BB2BC'),
])
cfg=N(N(w,'UserConfigurations'),'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
for name,colors in palettes:N(cfg,'ColorOption',id=name,displayName=name,colors=colors)
scene=N(w,'Scene',backgroundColor='#000000')
active=G(scene,'Active');variant(active,0)
math_container=active
# Integer 1 Hz 90-second phase for discrete state (run/walk, countdown, sky, road).
sec90='(([HOUR_0_23]*3600+[MINUTE]*60+[SECOND])%90)'
ref(math_container,'runway_phase','([HOUR_0_23]*3600+[MINUTE]*60+[SECOND]+[MILLISECOND]/1000)%90')
p=R('runway_phase');ref(math_container,'runway_run',f'{sec90}<60?1:0');go=R('runway_run')
ref(math_container,'runway_age',f'{go}==1?{p}:{p}-60');age=R('runway_age')
ref(math_container,'runway_remain',f'{go}==1?60-{sec90}:90-{sec90}');rem=R('runway_remain')
ref(math_container,'runway_count',rem);count=R('runway_count')
ref(math_container,'runway_frame',f'floor({p}*3)');fr=R('runway_frame')
ref(math_container,'runway_blend',f'clamp({age}/0.72,0,1)');blend=R('runway_blend')
sky=G(active,'Sky')
# Gate the 0.72s sky crossfade to the two transition seconds (sec90 == 0 or 60).
sky_c=N(sky,'Condition');sky_es=N(sky_c,'Expressions')
N(sky_es,'Expression',name='xfade').text=f'{sec90}==0 || {sec90}==60'
sky_anim=G(N(sky_c,'Compare',expression='xfade'),'SkyXfade')
sky_stat=G(N(sky_c,'Default'),'SkyStatic')
for g in [0,1]:
    prev=img(sky_anim,'SkyPrevious'+str(g),'runway_sky_'+str(g),0,0,480,480)
    X(prev,'alpha',f'{go}!={g} && {age}<0.72 ? 255 : 0')
for g in [0,1]:
    curr=img(sky_anim,'SkyCurrent'+str(g),'runway_sky_'+str(g),0,0,480,480)
    X(curr,'alpha',f'{go}=={g}?round(255*{blend}*{blend}*(3-2*{blend})):0')
    curr_s=img(sky_stat,'SkyStatic'+str(g),'runway_sky_'+str(g),0,0,480,480)
    X(curr_s,'alpha',f'{go}=={g}?255:0')
# Retain 3Hz exact road ribbons. Reuse terrain, phase-dependent haze, horizon glow,
# and foreground as independent native layers; Push counts drawn bounds, not just bitmap pixels.
sample=f'({fr}/3)'
sample_age=f'({sample}<60?{sample}:{sample}-60)'
sample_rem=f'({sample}<60?60-{sample}:90-{sample})'
z=1/(1+20/4.85);a=1-z
shift=f'({(math.sin(a*1.73*math.pi-.18)-math.sin(-.18))*101*a}+sin({sample}*{math.tau}/30+.35)*{146*a*(1-a)})'
terrain=img(active,'Terrain','runway_terrain',-100,240,680,240);X(terrain,'x',f'-100+{shift}')
for g in [0,1]:
    halo=img(active,'Halo'+str(g),'runway_halo_'+str(g),78,152,324,324)
    X(halo,'x',f'78+{shift}');X(halo,'alpha',f'{go}=={g}?255:0')
# Invert Road dispatch: only 2 [MILLISECOND] checks (picking sub-frame 0, 1, 2
# within the second), then pure 1 Hz balanced binary trees on sec90 (0..89)!
road=G(active,'Road')
def road_sec_tree(parent,lo,hi,sub):
    if hi-lo==1:
        cf=canonical_frame(lo*3+sub)
        x,y,wi,he=bounds[str(cf)]
        img(parent,'Mask',f'runway_road_{cf}',x,y,wi,he);return
    mid=(lo+hi)//2
    c=N(parent,'Condition');e=N(c,'Expressions')
    N(e,'Expression',name='lt').text=f'{sec90}<{mid}'
    road_sec_tree(N(c,'Compare',expression='lt'),lo,mid,sub)
    road_sec_tree(N(c,'Default'),mid,hi,sub)
rc=N(road,'Condition');re_=N(rc,'Expressions')
N(re_,'Expression',name='sub0').text='[MILLISECOND]*3<1000'
N(re_,'Expression',name='sub1').text='[MILLISECOND]*3>=1000 && [MILLISECOND]*3<2000'
road_sec_tree(N(rc,'Compare',expression='sub0'),0,90,0)
road_sec_tree(N(rc,'Compare',expression='sub1'),0,90,1)
road_sec_tree(N(rc,'Default'),0,90,2)
# Shared 9 hue states correspond to the exact source smoothstep.
progress=ramp(sample_rem,10,21)
hue=f'round(({go}==1?1-{progress}:{progress})*8)'
select(active,'HorizonBand',hue,[(i,'runway_band_'+str(i)) for i in range(9)],0,308,480,24)
horizon=G(active,'Horizon')
X(horizon,'x',shift)
select(horizon,'Glow',hue,[(i,'runway_horizon_'+str(i)) for i in range(9)],129,239,222,150)
pulse_c=N(active,'Condition');pulse_es=N(pulse_c,'Expressions')
N(pulse_es,'Expression',name='pulsing').text=f'{sec90}==0 || {sec90}==60'
pulse_g=G(N(pulse_c,'Compare',expression='pulsing'),'PulseGroup')
for g in [0,1]:
    foreground=img(active,'Foreground'+str(g),'runway_foreground_'+str(g),0,410,480,70)
    X(foreground,'alpha',f'{go}=={g}?255:0')
    pulse=img(pulse_g,'Pulse'+str(g),'runway_pulse_'+str(g),80,270,320,210)
    X(pulse,'alpha',f'{go}=={g}?round((1-{ramp(sample_age,0,.68)})*255):0')
for g,ink,name in [(1,'#D6FF42','Run'),(0,'#62F6EF','Walk')]:
    q=G(active,name);X(q,'alpha',f'{go}=={g}?255:0')
    img(q,'Athlete','runway_athlete_'+str(g),138,51,52,46,ink)
    img(q,'PhaseLabel','runway_label_'+str(g),188,62,72,26,'#EDFAE8')
    select(q,'Countdown',count,[(i,'runway_count_'+str(i)) for i in range(1,61)],262,61,84,28,ink)
    dots(q,ink)
digits(active,0)
ambient=G(scene,'Ambient',alpha=0);variant(ambient,255)
digits(ambient,1);dots(ambient,color(2))
select(ambient,'Date','([DAY_OF_WEEK]-1)*31+[DAY]',[(i*31+j,f'runway_date_{i+1}_{j}') for i in range(7) for j in range(1,32)],174,62,132,26,color(3))
img(ambient,'RoadOutline','runway_ambient_road',122,326,236,106)
slot=N(scene,'ComplicationSlot',slotId=1,displayName='provider',x=190,y=449,width=100,height=22,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
N(slot,'BoundingRoundBox',x=0,y=0,width=100,height=22,cornerRadius=11)
variant(slot,0)
for typ,expr in [('SHORT_TEXT','[COMPLICATION.TEXT]'),('RANGED_VALUE','textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')]:
    a=N(slot,'Complication',type=typ);tx=N(N(a,'PartText',x=0,y=0,width=100,height=22),'Text',align='CENTER',maxLines=1);f=N(tx,'Font',family='SYNC_TO_DEVICE',size=14,color=color(0));t=N(f,'Template');t.text='%s';N(t,'Parameter',expression=expr)
a=N(slot,'Complication',type='MONOCHROMATIC_IMAGE');img(a,'ProviderIcon','[COMPLICATION.MONOCHROMATIC_IMAGE]',40,1,20,20,color(0));N(slot,'Complication',type='EMPTY')
E.indent(w,space='  ');E.ElementTree(w).write(P/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
# Exact source interval and asset checks across phase boundaries, dates, clock extremes.
contract=E.Element('WffContract',version='1')
fixtures=[(0,0),(1,1),(29,99),(30,0),(39,67),(53,0),(59,999),(60,0),(60,510),(89,999),(90,0),(86399,999),(34073,0),(34080,0),(34081,333)]
for i,(s,ms) in enumerate(fixtures):
    time=f'{s//3600:02}:{s//60%60:02}:{s%60:02}.{ms:03}'
    phase=(s+ms/1000)%90;run=phase<60;remain=(60 if run else 90)-phase
    day=29 if i%2==0 else 31; dow=3 if day==29 else 7
    date='2026-12-29' if day==29 else '2026-01-31'
    for mode in ['ACTIVE','AMBIENT']:
        q=N(contract,'Scenario',id=f'case{i}_{mode.lower()}',mode=mode,time=time,date=date)
        N(q,'Set',name='DAY_OF_WEEK',type='number',value=dow);N(q,'Set',name='DAY',type='number',value=day)
        N(q,'Visible',select="//Group[@name='Active']",count=1 if mode=='ACTIVE' else 0);N(q,'Visible',select="//Group[@name='Ambient']",count=0 if mode=='ACTIVE' else 1)
        if mode=='ACTIVE':
            import math
            N(q,'Visible',select="//Group[@name='Run']",count=int(run));N(q,'Visible',select="//Group[@name='Walk']",count=int(not run));N(q,'Resources',select="//Group[@name='Road']//Image",equals=f'runway_road_{canonical_frame(math.floor(phase*3))}')
            t=math.floor(phase*3)/3; rleft=(60 if run else 90)-t
            mix=max(0,min(1,(rleft-10)/11));mix=mix*mix*(3-2*mix)
            hueid=math.floor((1-mix if run else mix)*8+.5)
            az=1-1/(1+20/4.85)
            vshift=(math.sin(az*1.73*math.pi-.18)-math.sin(-.18))*101*az+math.sin(t*math.tau/30+.35)*146*az*(1-az)
            N(q,'Resources',select="//Group[@name='HorizonBand']//Image",equals=f'runway_band_{hueid}')
            N(q,'Resources',select="//Group[@name='Horizon']//Image",equals=f'runway_horizon_{hueid}')
            N(q,'Attribute',select="//Group[@name='Horizon']",target='x',equals=vshift,epsilon='.0001')
            name='Run' if run else 'Walk';N(q,'Resources',select=f"//Group[@name='{name}']//Group[@name='Countdown']//Image",equals=f'runway_count_{math.ceil(remain)}')
        else:
            N(q,'Resources',select="//Group[@name='Date']//Image",equals=f'runway_date_{dow}_{day}');N(q,'Visible',select="//PartImage[@name='RoadOutline']",count=1)
        for name,i2 in zip(['HourTens','HourOnes','MinuteTens','MinuteOnes'],f'{s//3600:02}{s//60%60:02}'):
            inner=int(name in ('HourOnes','MinuteTens'))
            group='Active' if mode=='ACTIVE' else 'Ambient'
            N(q,'Resources',select=f"//Group[@name='{group}']//Group[@name='{name}']//Image",equals=f'runway_num_{int(mode=="AMBIENT")}_{inner}_{i2}')
E.indent(contract,space='  ');E.ElementTree(contract).write(P/'source/verity-contract.xml',encoding='utf-8',xml_declaration=True)
