#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile actual native WFF groups from source-derived optical tiles and slot LUT."""
from pathlib import Path
import xml.etree.ElementTree as E
import json,math,sys,itertools
R=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1])
rows=json.loads((R/'slots.json').read_text())
slots=[(240,117,1),(240,342,1),(122,240,.73),(358,240,.73)]
def el(p,t,**d):return E.SubElement(p,t,{k:str(v) for k,v in d.items()})
def group(p,name,**d):return el(p,'Group',name=name,x=0,y=0,width=480,height=480,**d)
def trans(p,target,value):return el(p,'Transform',target=target,value=value)
def variant(p,value):return el(p,'Variant',mode='AMBIENT',target='alpha',value=value)
def subimg(p,n,x,y,w,h,tint=None,**kw):
    attrs=dict(x=round(x),y=round(y),width=round(w),height=round(h),**kw)
    if tint:attrs['tintColor']=tint
    item=el(p,'PartImage',**attrs);el(item,'Image',resource=n)
    return item
def cond(p,expressions):
    cc=el(p,'Condition');ex=el(cc,'Expressions')
    for n,x in expressions:el(ex,'Expression',name=n).text=x
    return [el(cc,'Compare',expression=n) for n,x in expressions]
def choose(p,name,values,expr,x,y,w,h,tint=None):
    g=group(p,name)
    comp=cond(g,[(f'o{i}',f'({expr}) == {i}') for i,n in values])
    for (i,n),q in zip(values,comp):subimg(q,n,x,y,w,h,tint)
    return g
s='[SECOND_MILLISECOND]'
def ramp(x,a,b):
    c=f'clamp(({x}-{a})/{b-a:.8g},0,1)'
    return f'({c}*{c}*(3-2*{c}))'
def ref(p,n,expr):
    d=el(p,'PartDraw',x=0,y=0,width=480,height=480)
    l=el(d,'Line',startX=0,startY=0,endX=0,endY=0);el(l,'Stroke',color='#00000000',thickness=1)
    trans(l,'startX',expr);el(l,'Reference',name=n,source='startX',defaultValue=0)
    return f'[REFERENCE.{n}]'
def slot_expr(col,minute):
    # Encode compact contiguous ranges from the original arrange() function.
    out='0'
    for k in (1,2,3):
        intervals=[]
        for val,g in itertools.groupby(range(720),key=lambda i:rows[i][col]==k):
            nums=list(g)
            if val:intervals.append((nums[0],nums[-1]))
        if not intervals: continue
        case=' || '.join(f'({minute} == {a})' if a==b else f'({minute} >= {a} && {minute} <= {b})' for a,b in intervals)
        out=f'(({case}) ? {k} : {out})'
    return out
r=E.Element('WatchFace',width='480',height='480',clipShape='CIRCLE')
el(r,'Metadata',key='CLOCK_TYPE',value='ANALOG');el(r,'Metadata',key='PREVIEW_TIME',value='11:04:47')
u=el(r,'UserConfigurations')
c=el(u,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
for name,colors in [
    ('original', '#F7FBFF #ACCCFF #D8E9FF #A3B0C9'),
    ('frost', '#F7FBFF #A4E8EE #D7F5FF #B0CCD2'),
    ('orchid', '#F7FBFF #D5BFFA #DCD2FF #BDB3DA'),
    ('coral', '#FFF4EE #FFC2AE #FFE2D6 #C9A99E'),
    ('jade', '#E9FFF6 #91E4CA #D8F9E9 #A4C9BB'),
    ('amber', '#FFF9EC #F6D58A #FFEBC0 #C8BA99'),
    ('moon', '#F3F7FF #BDC3D9 #E0E4F3 #A9AEC1'),
]:
    el(c,'ColorOption',id=name,displayName=name,colors=colors)
for k in ('date','counter'):
    l=el(u,'ListConfiguration',id=k,displayName=k,defaultValue='shown')
    for n in ('shown','hidden'):el(l,'ListOption',id=n,displayName=n)
scene=el(r,'Scene',backgroundColor='#000000')
base='[MINUTE]';hour='[HOUR_0_11]*30+[MINUTE]*0.5';minute=base+'*6'
common=group(scene,'Schedule')
now='([HOUR_0_11]*60+[MINUTE])'
previous='(([HOUR_0_11]*60+[MINUTE]+719)%720)'
for k in (0,1):
    for phase,t in (('n',now),('p',previous)):
        ref(common,f'verge_{phase}{k}',slot_expr(k,t))
active=group(scene,'Active',alpha=255);variant(active,0)
left=ref(active,'verge_left',f'({base}+{s}/60-(60-{s})/2)*6')
right=ref(active,'verge_right',f'({base}+{s}/60+(60-{s})/2)*6')
gap=ref(active,'verge_gap',f'60-{s}')
count=ref(active,'verge_countdown','60-[SECOND]')
field=group(active,'OpticalRibs');trans(field,'angle',minute)
idx=f'({s} < 2 ? floor({s}*4) : [SECOND]+6)'
choose(field,'FieldSample',[(i,'verge_field_'+str(i)) for i in range(66)],idx,0,0,480,480)
for n,ang in [('WaveLeft',left),('WaveRight',right)]:
    g=group(active,n);trans(g,'angle',ang);im=subimg(g,'verge_bead',221,10,38,38);trans(im,'alpha','255*'+ramp(s,.85,1.17))
flash=group(active,'HubPulse');trans(flash,'angle',minute)
f=subimg(flash,'verge_flash',192,-19,96,96);trans(f,'y','-19+422*'+ramp(s,.04,1.06));trans(f,'alpha','255*(1-'+ramp(s,.98,1.24)+')')
def slot_render(parent,which,aod=False):
    origin=106 if aod and which==0 else 117 if which==0 else 342
    g=group(parent,'AmbientClock' if aod else 'ClockReadout' if which==0 else 'CounterReadout')
    cur=f'[REFERENCE.verge_n{which}]';prior=f'[REFERENCE.verge_p{which}]'
    if aod:
        slot=cur
    else:
        # Fade-out, relocate while invisible, fade-in (one layer, no duplicate
        # glyph branches, avoids a visible path through the hands).
        slot=f'(({s} < .175 && {cur} != {prior}) ? {prior} : {cur})'
        fade=f'({cur} == {prior} ? 255 : 255*abs(2*{ramp(s,0,.35)}-1))'
        if which==1:fade=f'[CONFIGURATION.counter] == "shown" ? {fade} : 0'
        trans(g,'alpha',fade)
    z=f'({slot} >= 2 ? .73 : 1)'
    trans(g,'x',f'{slot} == 2 ? -118 : ({slot} == 3 ? 118 : 0)')
    trans(g,'y',f'(({slot} == 0 ? 117 : ({slot} == 1 ? 342 : 240))-240)-{z}*({origin}-240)')
    trans(g,'scaleX',z);trans(g,'scaleY',z)
    def im(parent,n,tx,ty,w,h,tint=None):return subimg(parent,n,tx,ty,w,h,tint)
    if which==0:
        if not aod:im(g,'verge_label_haze',140,12,200,200)
        ink='[CONFIGURATION.palette.3]' if aod else '[CONFIGURATION.palette.0]'
        choose(g,'HourPair',[(i,'verge_pair_'+str(i)) for i in range(24)],'[HOUR_0_23]',177,86,64,40,ink)
        im(g,'verge_colon',232,86,16,40,ink)
        choose(g,'MinutePair',[(i,'verge_pair_'+str(i)) for i in range(60)],'[MINUTE]',239,86,64,40,ink)
        if not aod:
            d=group(g,'DateStamp');trans(d,'alpha','[CONFIGURATION.date] == "shown" ? 255 : 0')
            # Compose the weekday and day separately to avoid 217 rarely-used
            # calendar branches. Each glyph mask comes from original outlines.
            choose(d,'WeekdayMask',[(i,'verge_week_'+str(i)) for i in range(1,8)],'[DAY_OF_WEEK]',192,131,54,22,'[CONFIGURATION.palette.1]')
            choose(d,'DayMask',[(i,'verge_day_'+str(i)) for i in range(1,32)],'[DAY]',246,131,42,22,'[CONFIGURATION.palette.1]')
    else:
        im(g,'verge_counter_haze',155,250,170,170)
        for sign,n in [(-1,'verge_sphere_l'),(1,'verge_sphere_r')]:
            q=im(g,n,227,312,26,26)
            trans(q,'x',f'227+({sign*24/60:.9g})*{gap}')
        choose(g,'CountdownMask',[(i,'verge_count_'+str(i)) for i in range(1,61)],count,208,345,64,28,'[CONFIGURATION.palette.2]')
slot_render(active,0);slot_render(active,1)
def hands(p,aod):
    if not aod:subimg(p,'verge_hub_haze',170,170,140,140)
    minuteG=group(p,'AmbientMinute' if aod else 'MinuteHand')
    trans(minuteG,'angle',minute if aod else minute+'+6*'+ramp(s,59.84,60));subimg(minuteG,'verge_aod_minute' if aod else 'verge_minute',216,5,48,255)
    hourG=group(p,'AmbientHour' if aod else 'HourHand');trans(hourG,'angle',hour if aod else hour+'+[SECOND]/120');subimg(hourG,'verge_aod_hour' if aod else 'verge_hour',216,5,48,255)
    subimg(p,'verge_hub_aod' if aod else 'verge_hub',226,226,28,28)
hands(active,False)
aod=group(scene,'Ambient',alpha=0);variant(aod,255)
subimg(aod,'verge_ambient_ring',0,0,480,480)
slot_render(aod,0,True)
hands(aod,True)
slot=el(scene,'ComplicationSlot',slotId=1,displayName='provider',x=204,y=380,width=72,height=28,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
el(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
el(slot,'BoundingRoundBox',x=0,y=0,width=72,height=28,cornerRadius=14)
variant(slot,0)
for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE'):
    c0=el(slot,'Complication',type=typ)
    allowed='[CONFIGURATION.counter] == "hidden" && [REFERENCE.verge_n0] != 1 && cos([MINUTE]*0.10471975511965977) > -0.76'
    p0=cond(c0,[('clear',allowed)])[0]
    if typ=='MONOCHROMATIC_IMAGE':
        subimg(p0,'[COMPLICATION.MONOCHROMATIC_IMAGE]',24,2,24,24,'[CONFIGURATION.palette.0]')
    else:
        ptxt=el(p0,'PartText',x=0,y=0,width=72,height=28)
        tx=el(ptxt,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
        font=el(tx,'Font',family='SYNC_TO_DEVICE',size=16,color='[CONFIGURATION.palette.0]')
        T=el(font,'Template');T.text='%s'
        exp='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else 'textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])'
        el(T,'Parameter',expression=exp)
el(slot,'Complication',type='EMPTY')
E.indent(r,space='  ');E.ElementTree(r).write(R/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
# Profile-independent strict contract: verify the actual rendered groups,
# geometry and selected asset leaves, not reference implementation internals.
c=E.Element('WffContract',version='1')
def ease(t,a,b):
    v=max(0,min(1,(t-a)/(b-a)));return v*v*(3-2*v)
def visible(r,name,count):
    el(r,'Visible',select=f'//Group[@name="{name}"]',count=count)
def attr(r,name,target,val):
    el(r,'Attribute',select=f'//Group[@name="{name}"]',target=target,equals=val,epsilon=.0001)
def resources(r,query,*names):
    el(r,'Resources',select=query,equals=' '.join(names))
def pose(r,name,slot,origin):
    x,y,z=slots[slot]
    for k,val in [('x',x-240),('y',y-240-z*(origin-240)),('scaleX',z),('scaleY',z)]:
        attr(r,name,k,val)
for idx,(h,m0,sec) in enumerate([(0,0,0),(1,15,.25),(1,15,.5),(1,15,.75),(3,59,59.95),(6,0,30),(10,8,31.6),(11,59,59.95),(23,59,0),(22,42,1.2),(22,42,1.5),(22,42,1.75)]):
    for mode in ('ACTIVE','AMBIENT'):
        is_active=mode=='ACTIVE'
        rr=el(c,'Scenario',id=f'{idx}-{mode}',mode=mode,date='2026-12-29',time=f'{h:02d}:{m0:02d}:{sec:06.3f}',zone='Asia/Almaty')
        for n,val in [('Active',int(is_active)),('Ambient',int(not is_active)),('OpticalRibs',int(is_active)),('ClockReadout',int(is_active)),('AmbientClock',int(not is_active)),('CounterReadout',int(is_active))]:visible(rr,n,val)
        now=rows[(h%12)*60+m0];prior=rows[((h%12)*60+m0-1)%720]
        cn='ClockReadout' if is_active else 'AmbientClock'
        cs=prior[0] if is_active and sec<.175 and now[0]!=prior[0] else now[0]
        pose(rr,cn,cs,117 if is_active else 106)
        resources(rr,f'//Group[@name="{cn}"]//Group[@name="HourPair"]//Image',f'verge_pair_{h}')
        resources(rr,f'//Group[@name="{cn}"]//Group[@name="MinutePair"]//Image',f'verge_pair_{m0}')
        hour_ang=h%12*30+m0*.5+(math.floor(sec)/120 if is_active else 0)
        minute_ang=m0*6+(6*ease(sec,59.84,60) if is_active else 0)
        attr(rr,'HourHand' if is_active else 'AmbientHour','angle',hour_ang)
        attr(rr,'MinuteHand' if is_active else 'AmbientMinute','angle',minute_ang)
        if is_active:
            # Countdown, selected field phase and actual crest group rotation.
            co=prior[1] if sec<.175 and now[1]!=prior[1] else now[1]
            pose(rr,'CounterReadout',co,342)
            resources(rr,'//Group[@name="CountdownMask"]//Image',f'verge_count_{60-math.floor(sec)}')
            field_idx=math.floor(sec*4) if sec<2 else math.floor(sec)+6
            resources(rr,'//Group[@name="FieldSample"]//Image',f'verge_field_{field_idx}')
            attr(rr,'OpticalRibs','angle',m0*6)
            for n,ang in [('WaveLeft',(m0+sec/60-(60-sec)/2)*6),('WaveRight',(m0+sec/60+(60-sec)/2)*6)]:
                shown=sec>.85
                el(rr,'Visible',select=f'//Group[@name="{n}"]/PartImage[Image[@resource="verge_bead"]]',count=int(shown))
                if shown:attr(rr,n,'angle',ang)
            flash=sec<1.24
            el(rr,'Visible',select='//Group[@name="HubPulse"]/PartImage[Image[@resource="verge_flash"]]',count=int(flash))
            if flash:attr(rr,'HubPulse','angle',m0*6)
            for n,sign in [('verge_sphere_l',-1),('verge_sphere_r',1)]:
                el(rr,'Attribute',select=f'//Group[@name="CounterReadout"]/PartImage[Image[@resource="{n}"]]',target='x',equals=227+sign*.4*(60-sec),epsilon=.0001)
            resources(rr,'//Group[@name="ClockReadout"]//Group[@name="WeekdayMask"]//Image','verge_week_3')
            resources(rr,'//Group[@name="ClockReadout"]//Group[@name="DayMask"]//Image','verge_day_29')
        else:
            visible(rr,'FieldSample',0)
            visible(rr,'CountdownMask',0)
            visible(rr,'HubPulse',0)
# Native editor choices must actually hide the date/countdown, while retaining clock.
for cfg in ('date','counter'):
    rr=el(c,'Scenario',id=f'hide-{cfg}',mode='ACTIVE',date='2026-12-29',time='10:08:31.600',zone='Asia/Almaty')
    el(rr,'Set',name='CONFIGURATION.'+cfg,type='string',value='hidden')
    visible(rr,'ClockReadout',1)
    visible(rr,'DateStamp',int(cfg!='date'))
    visible(rr,'CounterReadout',int(cfg!='counter'))
E.indent(c,space='  ');E.ElementTree(c).write(R/'source/verity-contract.xml',encoding='utf-8',xml_declaration=True)
