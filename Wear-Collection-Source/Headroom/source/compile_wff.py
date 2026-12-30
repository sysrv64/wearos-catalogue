#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Headroom source-authoring compiler. Native WFF text/arc/shape primitives,
small masks from approved R2 geometry; event countdown comes from the
calendar provider and no expression depends on a fast wall-clock source.
"""
import json
import math
from pathlib import Path
import xml.etree.ElementTree as X

ROOT = Path(__file__).resolve().parents[1]
GEOMETRY = json.loads((ROOT / 'source/asset-geometry.json').read_text())
LETTERS = json.loads((ROOT / 'source/letters.json').read_text())['text']
PALETTES = {
    'Ember': ['8c3b19','ffb596','3d251c','291b15','ffede5','ffede5','4e1d07','ffb596','ffb4ab','3a1606'],
    'Iris': ['bdd0ff','d7b9ff','273353','1c2231','edf1ff','101e40','301449','bdd0ff','902d23','101e40'],
    'Mint': ['a9e9d0','ffe39b','183e37','172928','ecfff6','0a3128','402906','a9e9d0','902d23','0a3128'],
    'Peach': ['ffd2c1','ffb4c8','512e32','302126','fff0e8','431d15','44152b','ffd2c1','902d23','431d15'],
    'Dusk': ['3b5389','d8befe','293247','232b3c','eef2ff','eff4ff','35144c','b9cfff','ffb79d','122649'],
    'Pistachio': ['d0f0a7','ffbf96','32412d','1e2a20','f4fce6','152e14','4b210d','d0f0a7','902d23','152e14'],
    'Graphite': ['e5e7ed','bec6d8','363940','202226','fcfcfc','101316','121623','e5e7ed','902d23','101316'],
    'Glacier': ['b1e7f5','c8d4ff','244352','1c3039','edfaff','15333e','26335d','b1e7f5','902d23','15333e'],
    'Lemon': ['f6e58d','ffc9a7','453d25','2d2a1f','fff9e7','352715','462318','f6e58d','902d23','352715'],
}
def color(i): return '[CONFIGURATION.palette.%d]' % i if i<5 else '[CONFIGURATION.palette_ink.%d]' % (i-5)
def node(p, tag, **attrs):
    return X.SubElement(p,tag,{k:str(v) for k,v in attrs.items()})
def group(p, name, ambient=None, **attrs):
    g=node(p,'Group',name=name,x=0,y=0,width=480,height=480,**attrs)
    if ambient is not None:
        g.set('alpha','0' if ambient else '255')
        node(g,'Variant',mode='AMBIENT',target='alpha',value='255' if ambient else '0')
    return g
def part(p, kind, name, x,y,w,h, **attrs):
    return node(p,kind,name=name,x=x,y=y,width=w,height=h,**attrs)
def image(p, resource, tint, name=None, box=None):
    if box is None:
        g=GEOMETRY[resource]
        box=(g['x'],g['y'],g['w'],g['h'])
    e=part(p,'PartImage',name or resource,*box,tintColor=tint)
    node(e,'Image',resource=resource)
    return e
def icon(p,name,x,y,size,tint):
    size=round(size*38/32)
    return image(p,'hr_icon_'+name,tint,name,box=(round(x-size/2),round(y-size/2),size,size))
def dot(p,name,x,y,r,tint):
    w=math.ceil(r*2)+2
    i=part(p,'PartDraw',name,math.floor(x-w/2),math.floor(y-w/2),w,w)
    e=node(i,'Ellipse',x=x-math.floor(x-w/2)-r,y=y-math.floor(y-w/2)-r,width=2*r,height=2*r)
    node(e,'Fill',color=tint)
    return i
def panel(p,name,tint,x=False):
    return image(p,'hr_'+name+('_outline' if x else ''),tint)
def text(p,name,x,y,w,h,tint,size,*,expr=None,literal=None,bitmap=None):
    partText=part(p,'PartText',name,round(x-w/2),round(y-h/2),w,h)
    t=node(partText,'Text',align='CENTER',maxLines=1,ellipsis='TRUE' if not bitmap else 'FALSE')
    f=node(t,'BitmapFont',family=bitmap,size=size,color=tint) if bitmap else node(t,'Font',family='headroom_text',size=round(size*2048/1434,2),color=tint,letterSpacing='-0.0122')
    if literal is not None: f.text=literal
    else:
        template=node(f,'Template')
        if isinstance(expr,tuple):
            template.text=expr[0]
            for value in expr[1:]:node(template,'Parameter',expression=value)
        else:
            template.text='%s';node(template,'Parameter',expression=expr)
    return partText
def condition(p,expr):
    c=node(p,'Condition'); e=node(c,'Expressions')
    node(e,'Expression',name='show').text=expr
    return node(c,'Compare',expression='show'),node(c,'Default')
def choose(num, values, default):
    return '(' + ''.join(f'({num} == {i}) ? {v} : ' for i,v in values) + default + ')'
def tracking_width(ch):
    return round((LETTERS[ch][2]-25)/1434,6)
def label_widths():
    """The approved R2 uses glyph advance widths to centre the date and charge group.
    Integer data only changes on the day/battery boundary; no time-based animation source."""
    days=['Sun','Mon','Tue','Wed','Thu','Fri','Sat']
    day_width=choose('[DAY_OF_WEEK]',[(i+1,round(sum(tracking_width(c) for c in day),6)) for i,day in enumerate(days[:-1])],str(round(sum(tracking_width(c) for c in days[-1]),6)))
    d=lambda expr:choose(expr,[(i,tracking_width(str(i))) for i in range(9)],str(tracking_width('9')))
    date_raw=f'(25 * ({day_width} + {tracking_width(" ")} + ([DAY] >= 10 ? {d("floor([DAY] / 10)")} : 0) + {d("[DAY] % 10")} + {25/1434:.6f}))'
    bat_raw=f'(22.5 * (([BATTERY_PERCENT] == 100 ? {tracking_width("1")} : 0) + ([BATTERY_PERCENT] >= 10 ? {d("floor([BATTERY_PERCENT] / 10) % 10")} : 0) + {d("[BATTERY_PERCENT] % 10")} + {tracking_width("%")} + {25/1434:.6f}))'
    date_w=f'clamp({date_raw}, 1, 108)'
    bat_w=f'clamp({bat_raw}, 1, ([BATTERY_PERCENT] == 100 ? 71 : ([BATTERY_PERCENT] < 10 ? 42 : 55)))'
    split=f'(240 + ({date_w} - ({bat_w} + 38)) / 2)'
    return date_w,bat_w,split,date_raw,bat_raw

def native_battery(p, tint, split):
    d=part(p,'PartDraw','BatteryIcon',255,61,34,32)
    node(d,'Transform',target='x',value=f'round({split} + 14)')
    scale=27.5/32
    # Same authored body/tip as icon() at scale 27.5/32.
    body=node(d,'RoundRectangle',x=17-15*scale,y=16-9.3*scale,width=27*scale,height=18.6*scale,cornerRadiusX=4.3*scale,cornerRadiusY=4.3*scale)
    node(body,'Stroke',color=tint,thickness=round(2.8*scale,3),cap='ROUND')
    tip=node(d,'Line',startX=17+16*scale,startY=16-2.6*scale,endX=17+16*scale,endY=16+2.6*scale)
    node(tip,'Stroke',color=tint,thickness=round(2.7*scale,3),cap='ROUND')
    r=node(d,'RoundRectangle',x=17-12*scale,y=16-6.2*scale,width=21*scale,height=12.4*scale,cornerRadiusX=1.5*scale,cornerRadiusY=1.5*scale)
    node(r,'Transform',target='width',value=f'{21*scale:.5f} * clamp([BATTERY_PERCENT] / 100.0, 0, 1)')
    node(r,'Fill',color=tint)

def core(p,ambient):
    if not ambient:panel(p,'head',color(0))
    tint=color(7) if ambient else color(5)
    date_w,bat_w,split,date_raw,bat_raw=label_widths()
    date=text(p,'Date',175,76,160,45,tint,25.2,expr=('%s %s','[DAY_OF_WEEK_S]','numberFormat("0", [DAY])'))
    # Match the concept's English abbreviated date but never override local time zone.
    date.insert(0,X.Element('Localization',{'locales':'en_US'}))
    date.insert(1,X.Element('Transform',{'target':'x','value':f'round(123 - {bat_w}/2)'}))
    date.insert(2,X.Element('Transform',{'target':'scaleX','value':f'clamp({date_w}/{date_raw}, 0, 1)'}))
    dot_part=dot(p,'DateSeparator',247,77,3.3,tint)
    dot_part.insert(0,X.Element('Transform',{'target':'x','value':f'round({split}-5)'}))
    low,normal=condition(p,'[BATTERY_PERCENT] <= 10')
    for b,fg in ((low,'#ffb79d' if ambient else color(8)),(normal,tint)):
        native_battery(b,fg,split)
        lbl=text(b,'BatteryPercent',330,77,95,42,fg,22.5,expr=('%s%%','numberFormat("0", [BATTERY_PERCENT])'))
        lbl.insert(0,X.Element('Localization',{'locales':'en_US'}))
        lbl.insert(1,X.Element('Transform',{'target':'x','value':f'round(228.5 + {date_w}/2)'}))
        lbl.insert(2,X.Element('Transform',{'target':'scaleX','value':f'clamp({bat_w}/{bat_raw}, 0, 1)'}))
    digit_groups=[(p,False)]
    if ambient:
        original,eco=condition(p,'[CONFIGURATION.aod_style] == "original"')
        digit_groups=[(original,False),(eco,True)]
    for digit_group,outline in digit_groups:
        for name,x,value,side in (
            ('HourTens',240-134*352/348,'floor([HOUR_0_23] / 10)','l'),
            ('HourUnits',240-54*352/348,'[HOUR_0_23] % 10','r'),
            ('MinuteTens',240+54*352/348,'[MINUTE_TENS_DIGIT]','l'),
            ('MinuteUnits',240+134*352/348,'[MINUTE_UNITS_DIGIT]','r')):
            t=text(digit_group,name,x,179,81,108,tint,108,expr=f'numberFormat("0", {value})',bitmap='headroom_digit_'+side+('_outline' if outline else ''))
            t.insert(0,X.Element('Localization',{'locales':'en_US'}))
        dot(digit_group,'ColonTop',240,179-99*.188,99*.081,tint)
        dot(digit_group,'ColonBottom',240,179+99*.188,99*.081,tint)
    panel(p,'agenda','#484959' if ambient else color(2),ambient)
    agenda_empty(p,ambient)

def picker_layout(p,ambient):
    if not ambient:
        metrics,detail=condition(p,'[CONFIGURATION.middle_display] == "metrics"')
    else: metrics=p
    panel(metrics,'left','#484959' if ambient else color(3),ambient)
    panel(metrics,'right','#484959' if ambient else color(3),ambient)
    pd=part(metrics,'PartDraw','PulseSquircle',186,260,108,103)
    if ambient:
        rr=node(pd,'RoundRectangle',x=1.2,y=1.2,width=105.6,height=100.6,cornerRadiusX=32.8,cornerRadiusY=32.8)
        node(rr,'Stroke',color=color(1),thickness=2.4,cap='ROUND')
    else:
        rr=node(pd,'RoundRectangle',x=0,y=0,width=108,height=103,cornerRadiusX=34,cornerRadiusY=34)
        node(rr,'Fill',color=color(1))
    native_metric(metrics,'steps',ambient)
    native_metric(metrics,'heart',ambient)
    native_metric(metrics,'weather',ambient)
    if not ambient:
        panel(detail,'detail',color(1))
        text(detail,'NoDetails',240,311,325,52,color(6),25,literal='No calendar data')

def native_metric(p,metric,ambient):
    fg=color(7) if ambient else color(4)
    if metric=='steps':
        icon(p,'steps',111,290,33,color(7))
        v=text(p,'StepsValue',111,331,146,44,fg,31,expr='[STEP_COUNT] < 0 ? "–" : ([STEP_COUNT] > 99999 ? "99999+" : numberFormat("0", [STEP_COUNT]))')
        v.insert(0,X.Element('Transform',{'target':'scaleX','value':'[STEP_COUNT] > 99999 ? 0.76 : ([STEP_COUNT] >= 10000 ? 0.90 : 1.0)'}))
    elif metric=='heart':
        tint=color(1) if ambient else color(6)
        icon(p,'heart',240,291,29,tint)
        v=text(p,'PulseValue',240,330,76,42,tint,30,expr='[HEART_RATE] > 0 && [HEART_RATE] <= 240 ? numberFormat("0", round([HEART_RATE])) : "–"')
        for axis in ('scaleX','scaleY'):v.insert(0,X.Element('Transform',{'target':axis,'value':'[HEART_RATE] >= 100 ? 0.933333 : 1.0'}))
    else:
        has,miss=condition(p,'[WEATHER.IS_AVAILABLE]')
        day,night=condition(has,'[WEATHER.IS_DAY]')
        icon(day,'sky',368,292,36,color(7));icon(night,'moon',368,292,36,color(7))
        text(has,'Temperature',368,331,100,44,fg,32,expr=('%s°','numberFormat("0;−0", [WEATHER.TEMPERATURE])'))
        issue,noissue=condition(has,'[WEATHER.IS_ERROR]')
        dot(issue,'WeatherError',410,283,3,'#ffb59d')
        icon(miss,'therm',368,292,35,'#898991')
        text(miss,'TemperatureUnavailable',368,331,100,42,fg,31,literal='–')

def metric_backdrop(g,metric,ambient):
    """Opaque tile fill covering the default built-in readout when a real provider is bound."""
    if metric=='heart':
        pd=part(g,'PartDraw','ProviderPulseBg',186,260,108,103)
        rr_fill=node(pd,'RoundRectangle',x=0,y=0,width=108,height=103,cornerRadiusX=34,cornerRadiusY=34)
        node(rr_fill,'Fill',color='#000000' if ambient else color(1))
        if ambient:
            rr_edge=node(pd,'RoundRectangle',x=1.2,y=1.2,width=105.6,height=100.6,cornerRadiusX=32.8,cornerRadiusY=32.8)
            node(rr_edge,'Stroke',color=color(1),thickness=2.4,cap='ROUND')
    else:
        name='left' if metric=='steps' else 'right'
        if ambient:
            panel(g,name,'#000000')
            panel(g,name,'#484959',True)
        else:
            panel(g,name,color(3))

def metric_slot(scene,ident,metric,box):
    x,y,w,h,tx,ty,tw=box
    s=node(scene,'ComplicationSlot',slotId=ident,displayName='metric_'+metric,x=0,y=0,width=480,height=480,supportedTypes='EMPTY SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE',isCustomizable='TRUE')
    node(s,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
    node(s,'BoundingBox',x=x,y=y,width=w,height=h)
    for kind in ('EMPTY','SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE'):
        comp=node(s,'Complication',type=kind)
        # Default built-in readouts live in Active/Ambient beneath this slot so
        # Wear OS NO_DATA complications never erase them.
        if kind=='EMPTY':continue
        for ambient in (False, True):
            g=group(comp,metric+kind+('Ambient' if ambient else 'Active'),ambient)
            if not ambient: g,_=condition(g,'[CONFIGURATION.middle_display] == "metrics"')
            tint=(color(1) if ambient else color(6)) if metric=='heart' else color(7) if ambient else color(4)
            metric_backdrop(g,metric,ambient)
            if kind=='MONOCHROMATIC_IMAGE':
                draw=part(g,'PartImage','ProviderIcon',tx-21,ty-21,42,42,tintColor=tint)
                node(draw,'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
            else:
                # Native providers control their own text; do not attach a false
                # heart/step/weather label to an unrelated selected provider.
                text(g,'ProviderTitle',tx,290,tw,32,tint,20,expr='[COMPLICATION.TITLE]')
                expr='[COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : "–"'
                if kind=='RANGED_VALUE':expr='[COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0", [COMPLICATION.RANGED_VALUE_VALUE])'
                text(g,'ProviderValue',tx,ty,tw,42,tint,25,expr=expr)
# The companion CalendarWindowDataSource exposes a bounded calendar-only
# time to target, never navigation ETA. The fixed protocol titles and range
# must match before treating values as seconds. Other providers are not parsed.
LEFT = 'clamp(ceil([COMPLICATION.RANGED_VALUE_VALUE]), 0, 86400)'
VALID_WINDOW = ('[COMPLICATION.RANGED_VALUE_MIN] == 0 && [COMPLICATION.RANGED_VALUE_MAX] == 86400 && '
                '[COMPLICATION.RANGED_VALUE_VALUE] > 0 && [COMPLICATION.RANGED_VALUE_VALUE] <= 86400 && '
                '([COMPLICATION.TITLE] == "START" || [COMPLICATION.TITLE] == "END") && '
                'textLength([COMPLICATION.TEXT]) == 5 && subText([COMPLICATION.TEXT], 2, 3) == ":"')
def four_quarters(p,ambient,tint):
    """Four small, native arcs and cursor driven by provider data only."""
    v=f'clamp((ceil({LEFT}/60)*60)/3600, 0, 1)' if ambient else f'clamp({LEFT}/3600, 0, 1)'
    track='#393846' if ambient else '#42ffffff'
    angle=lambda x: round(180 + (.41-.82*x)*180/math.pi,5)
    for i in range(4):
        lo=i/4+.029; hi=(i+1)/4-.029
        pd=part(p,'PartDraw','QuarterTrack'+str(i),152,426,176,30)
        ar=node(pd,'Arc',centerX=88,centerY=-186,width=416,height=416,startAngle=angle(hi),endAngle=angle(lo),direction='CLOCKWISE')
        node(ar,'Stroke',color=track,thickness=6.7,cap='ROUND')
        show,_=condition(p,f'{v} > {lo}')
        pd=part(show,'PartDraw','QuarterFill'+str(i),152,426,176,30)
        ar=node(pd,'Arc',centerX=88,centerY=-186,width=416,height=416,startAngle=angle(lo),endAngle=angle(lo),direction='COUNTER_CLOCKWISE')
        tr=node(ar,'Transform',target='endAngle',value=f'180 + (0.41 - 0.82 * clamp({v}, 0, {hi})) * 57.295779513')
        if not ambient:node(tr,'Animation',duration='0.18',fps='15',interpolation='LINEAR')
        node(ar,'Stroke',color=tint,thickness=6.7,cap='ROUND')
    d=part(p,'PartDraw','RangeCursor',233,441,14,14)
    for target,fn in (('x','cos'),('y','sin')):
        tr=node(d,'Transform',target=target,value=f'round(240 + 208 * {fn}(1.980796327 - 0.82 * {v}) - 7)')
        if not ambient:node(tr,'Animation',duration='0.18',fps='15',interpolation='LINEAR')
    e=node(d,'Ellipse',x=.9,y=.9,width=12.2,height=12.2)
    node(e,'Fill',color=tint)

def agenda_empty(p,ambient):
    icon(p,'cal',141,409,27,color(1))
    t=text(p,'CalendarUnavailable',263,406,245,39,color(7) if ambient else color(4),20,literal='No calendar data')
    t.insert(0,X.Element('Transform',{'target':'scaleX','value':'0.84'}))

def localized(t):
    t.insert(0,X.Element('Localization',{'locales':'en_US'}))
    return t

def calendar_badge(p,ambient,ends,has_arc):
    accent=color(7) if ends else color(1)
    y=402 if has_arc else 407
    x=307 if has_arc else 299
    w=90 if has_arc else 107
    # The dedicated watch provider formats the actual target instant in its
    # local time zone. No wall-clock arithmetic, midnight/DST drift, or tick
    # dependency is introduced by this face.
    stamp='[COMPLICATION.TEXT]'
    fg=color(7) if ambient else color(4)
    if ends:
        ends_label=text(p,'EndsLabel',146 if has_arc else 139,y,80,39,accent,19,literal='Ends')
        ends_label.insert(0,X.Element('Transform',{'target':'scaleX','value':'0.75' if has_arc else '0.65'}))
        readout=localized(text(p,'CalendarTarget',217 if has_arc else 203,y,128,38,fg,23,expr=stamp))
        readout.insert(1,X.Element('Transform',{'target':'scaleX','value':'0.64' if has_arc else '0.59'}))
    else:
        icon(p,'cal',141 if has_arc else 139,y+1,27,accent)
        readout=localized(text(p,'CalendarTarget',206 if has_arc else 199,y,128,39,fg,25,expr=stamp))
        readout.insert(1,X.Element('Transform',{'target':'scaleX','value':'0.79' if has_arc else '0.74'}))
    if not ambient:
        pd=part(p,'PartDraw','CalendarPill',round(x-w/2),y-20,w,41)
        rr=node(pd,'RoundRectangle',x=0,y=0,width=w,height=41,cornerRadiusX=20.5,cornerRadiusY=20.5)
        node(rr,'Fill',color=accent)
    badge_ink=accent if ambient else color(9 if ends else 6)
    minute=f'ceil({LEFT}/60)'
    if has_arc:
        if ambient:
            localized(text(p,'CalendarCountdown',x,y,w-10,39,badge_ink,23,expr=('%sm',f'numberFormat("0", {minute})')))
        else:
            final,coarse=condition(p,f'{LEFT} < 60')
            localized(text(final,'CalendarCountdownSeconds',x,y,w-10,39,badge_ink,23,expr=('%ss',f'numberFormat("0", {LEFT})')))
            localized(text(coarse,'CalendarCountdownMinutes',x,y,w-10,39,badge_ink,23,expr=('%sm',f'numberFormat("0", {minute})')))
    else:
        rem,hour=condition(p,f'{minute} % 60 > 0')
        localized(text(rem,'CalendarCountdownLong',x,y,w-10,39,badge_ink,21,
            expr=('%sh%sm',f'numberFormat("0", floor({minute}/60))',f'numberFormat("0", {minute} % 60)')))
        localized(text(hour,'CalendarCountdownHours',x,y,w-10,39,badge_ink,21,
            expr=('%sh',f'numberFormat("0", floor({minute}/60))')))
    if has_arc:four_quarters(p,ambient,accent)

def agenda_slot(scene):
    s=node(scene,'ComplicationSlot',slotId=3,displayName='metric_calendar',x=0,y=0,width=480,height=480,supportedTypes='RANGED_VALUE EMPTY',isCustomizable='TRUE')
    node(s,'DefaultProviderPolicy',
         primaryProvider='studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.CalendarWindowDataSource',
         primaryProviderType='RANGED_VALUE',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
    # The right-hand badge opens the Wearhyst calendar window provider.
    # The left-hand calendar icon uses the independent native NEXT_EVENT provider.
    node(s,'BoundingBox',x=220,y=380,width=140,height=46)
    for kind in ('EMPTY','RANGED_VALUE'):
        comp=node(s,'Complication',type=kind)
        if kind=='EMPTY':continue
        for ambient in (False,True):
            g=group(comp,'CalendarWindow'+kind+('Ambient' if ambient else 'Active'),ambient)
            valid,_=condition(g,VALID_WINDOW)
            if ambient:
                panel(valid,'agenda','#000000')
                panel(valid,'agenda','#484959',True)
            else:
                panel(valid,'agenda',color(2))
            starts,ends=condition(valid,'[COMPLICATION.TITLE] == "START"')
            for branch,end in ((starts,False),(ends,True)):
                short,long=condition(branch,f'{LEFT} <= 3600')
                calendar_badge(short,ambient,end,True)
                calendar_badge(long,ambient,end,False)

def detail_slot(scene):
    s=node(scene,'ComplicationSlot',slotId=4,displayName='metric_event_details',x=0,y=0,width=480,height=480,supportedTypes='LONG_TEXT SHORT_TEXT EMPTY',isCustomizable='TRUE')
    node(s,'DefaultProviderPolicy',defaultSystemProvider='NEXT_EVENT',defaultSystemProviderType='LONG_TEXT')
    # A separate calendar app button on the bottom left: does not overlap
    # the countdown provider or the three selectable metric hit regions.
    node(s,'BoundingBox',x=100,y=380,width=111,height=46)
    for kind in ('EMPTY','LONG_TEXT','SHORT_TEXT'):
        comp=node(s,'Complication',type=kind)
        if kind=='EMPTY':continue
        g=group(comp,'CalendarDetails'+kind,False)
        detail,_=condition(g,'[CONFIGURATION.middle_display] == "agenda"')
        panel(detail,'detail',color(1))
        # Only the system provider's actual text/title. The separate
        # provider does not prove it describes the same event as Wearhyst.
        title=text(detail,'DetailTitle',240,294,326,60,color(6),29,expr='[COMPLICATION.TITLE] != "" ? [COMPLICATION.TITLE] : "Calendar"')
        icon(detail,'cal',151,334,21,color(6))
        text(detail,'DetailContent',255,333,220,44,color(6),20,expr='[COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : "–"')

def emit(output=ROOT):
    (output/'res/raw').mkdir(parents=True,exist_ok=True)
    (output/'res/values').mkdir(parents=True,exist_ok=True)
    root=X.Element('WatchFace',{'width':'480','height':'480','clipShape':'CIRCLE'})
    node(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL')
    node(root,'Metadata',key='PREVIEW_TIME',value='08:17:00')
    fs=node(root,'BitmapFonts')
    for side in ('l','r'):
        for outline in (False,True):
            suffix='_outline' if outline else ''
            f=node(fs,'BitmapFont',name='headroom_digit_'+side+suffix)
            for digit in range(10):node(f,'Character',name=digit,resource='hr_digit_'+side+str(digit)+suffix,width=81,height=108)
    u=node(root,'UserConfigurations')
    p=node(u,'ColorConfiguration',id='palette',displayName='palette',defaultValue='ember')
    strings={'app_name':'Headroom','palette':'Surface palette','palette_ink':'Ink palette','middle_display':'Middle display','metrics':'Three readings','agenda':'Calendar detail',
        'metric_steps':'Left tile (empty = steps)','metric_heart':'Heart tile (empty = heart rate)','metric_weather':'Right tile (empty = weather)','aod_style':'Always-on clock', 'aod_outline':'Outline (economical)', 'aod_original':'Solid (original concept)', 'metric_calendar':'Calendar countdown (Wearhyst)', 'metric_event_details':'Calendar details (independent provider)'}
    ink=node(u,'ColorConfiguration',id='palette_ink',displayName='palette_ink',defaultValue='ember')
    for name, colors in PALETTES.items():
        key=name.lower()
        node(p,'ColorOption',id=key,displayName='palette_'+key,colors=' '.join('#'+v.upper() for v in colors[:5]))
        node(ink,'ColorOption',id=key,displayName='palette_'+key,colors=' '.join('#'+v.upper() for v in colors[5:]))
        strings['palette_'+key]=name
    cfg=node(u,'ListConfiguration',id='middle_display',displayName='middle_display',defaultValue='metrics')
    for name in ('metrics','agenda'):node(cfg,'ListOption',id=name,displayName=name)
    cfg=node(u,'ListConfiguration',id='aod_style',displayName='aod_style',defaultValue='outline')
    for name in ('outline','original'):node(cfg,'ListOption',id=name,displayName='aod_'+name)
    flavors=node(u,'Flavors',defaultValue='ember')
    for name in PALETTES:
        key=name.lower()
        flavor=node(flavors,'Flavor',id=key,displayName='palette_'+key)
        node(flavor,'Configuration',id='palette',optionId=key)
        node(flavor,'Configuration',id='palette_ink',optionId=key)
        node(flavor,'Configuration',id='middle_display',optionId='metrics')
        node(flavor,'Configuration',id='aod_style',optionId='outline')
    scene=node(root,'Scene',backgroundColor='#000000')
    for ambient in (False,True):
        g=group(scene,'Ambient' if ambient else 'Active',ambient)
        core(g,ambient);picker_layout(g,ambient)
    metric_slot(scene,0,'steps',(35,260,143,103,111,331,111))
    metric_slot(scene,1,'heart',(186,260,108,103,240,330,80))
    metric_slot(scene,2,'weather',(302,260,143,103,368,331,106))
    agenda_slot(scene)
    detail_slot(scene)
    serial=0
    for cond in root.iter("Condition"):
        for branch in list(cond):
            if branch.tag not in ("Compare","Default"):continue
            if not len(branch):
                if branch.tag == "Default":cond.remove(branch)
                continue
            if len(branch)>1:
                serial+=1
                contents=list(branch)
                for child in contents:branch.remove(child)
                wrapper=group(branch,f"Branch{serial}")
                wrapper.extend(contents)
    X.indent(root,space='  ')
    X.ElementTree(root).write(output/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
    sr=X.Element('resources')
    for name,value in strings.items():node(sr,'string',name=name).text=value
    X.indent(sr,space='  ')
    X.ElementTree(sr).write(output/'res/values/strings.xml',encoding='utf-8',xml_declaration=True)

if __name__=='__main__':emit()
