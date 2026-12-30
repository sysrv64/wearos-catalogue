#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Waymark R2: native scene, one-way data bindings and compact icon masks."""
from pathlib import Path
import xml.etree.ElementTree as E
import json, math

ROOT = Path(__file__).resolve().parents[1]
PALETTES = {
    'tide': ('Tide', '#75F0DA #8CC7FF #EFF7FB #FFCB99 #143134'),
    'solar': ('Solar', '#FFCE83 #75E4CF #FFF8EA #FFC091 #2E2A20'),
    'clay': ('Clay', '#FFA990 #BEA7FF #FFF1EE #FFDC99 #361F22'),
    'iris': ('Iris', '#CFBAFF #83CEFF #F9F5FF #FFB5BA #27233E'),
    'fog': ('Fog', '#F0F3F5 #B2BCC8 #F4F7FF #DDE3ED #262A30'),
    'leaf': ('Leaf', '#BCE989 #7FD6CA #F3FFE8 #FFD5A5 #1D3022'),
}
A,B,W,D,BG = (f'[CONFIGURATION.palette.{i}]' for i in range(5))
VAL = '[COMPLICATION.RANGED_VALUE_VALUE]'
LO = '[COMPLICATION.RANGED_VALUE_MIN]'
HI = '[COMPLICATION.RANGED_VALUE_MAX]'
TEXT = '[COMPLICATION.TEXT]'
TITLE = '[COMPLICATION.TITLE]'
NOW = '([HOUR_0_23] * 60 + [MINUTE])'
ARRIVAL = f'clamp({TEXT},0,1439)'
EVENT_LEFT = f'(({VAL} - {NOW} + 1440) % 1440)'
WALK = f'(({ARRIVAL} - {NOW} + 1440) % 1440)'
SPARE = f'({EVENT_LEFT} - {WALK})'
RATIO = f'clamp({WALK} / clamp({EVENT_LEFT},1,1440),0,1)'
# Absolute local minutes. A real provider must expire at/before event or ETA,
# invalidate on mismatched route binding/time-zone/clock changes and publish no stale sample.
def ascii_digit(i):
    c=f'subText({TEXT},{i},{i+1})'
    return '('+' || '.join([f'textLength({TEXT}) <= {i}']+[f'{c} == "{d}"' for d in range(10)])+')'
ASCII_MINUTE = (' && '.join([f'textLength({TEXT}) > 0', f'textLength({TEXT}) <= 4',
                 f'(textLength({TEXT}) == 1 || subText({TEXT},0,1) != "0")',
                 *(ascii_digit(i) for i in range(4)), f'clamp({TEXT},0,9999) <= 1439']))
ROUTE_OK = (f'({LO} == 0 && {HI} == 1439 && {TITLE} == "WM2" && '
            f'{VAL} >= 0 && {VAL} <= 1439 && floor({VAL}) == {VAL} && '
            f'{ASCII_MINUTE} && {EVENT_LEFT} > 0 && {WALK} > 0)')
DAILY = '[REFERENCE.route_visible] == 0'
NORMAL = '[CONFIGURATION.aod] != "time"'
OVERVIEW = '[CONFIGURATION.aod] == "overview"'
strings, settings, slots = {}, [], []
_serial = 0
def n(prefix):
    global _serial
    _serial += 1
    return prefix+str(_serial)
def attr(x):
    if isinstance(x,float):return f'{x:.5f}'.rstrip('0').rstrip('.')
    return str(x)
def sub(p, tag, **kw):
    return E.SubElement(p,tag,{k:attr(v) for k,v in kw.items()})
def box(p,tag,x=0,y=0,width=480,height=480,**kw):
    return sub(p,tag,x=round(x),y=round(y),width=max(1,round(width)),height=max(1,round(height)),**kw)
def grp(p,label='g',**kw):
    return box(p,'Group',name=n(label),**kw)
def tf(p,target,value,animate=False,**kw):
    t=sub(p,'Transform',target=target,value=value)
    if animate:sub(t,'Animation',duration=.30,fps=15,interpolation='LINEAR',**kw)
    return t
def color_attr(p,key,value):
    if value.startswith('#') or (value.startswith('[CONFIGURATION.') and value.endswith(']') and '?' not in value):
        p.set(key,value)
    else:
        p.set(key,'#FFFFFF')
        tf(p,key,value)
def ref(p,name,source,default=0):return sub(p,'Reference',name=name,source=source,defaultValue=default)
def show(p,expr):
    c=sub(p,'Condition')
    sub(sub(c,'Expressions'),'Expression',name='visible').text=expr
    return grp(sub(c,'Compare',expression='visible'),'conditional')
def choose(p, expressions):
    c=sub(p,'Condition'); e=sub(c,'Expressions')
    for i,x in enumerate(expressions):sub(e,'Expression',name=f'case{i}').text=x
    return [grp(sub(c,'Compare',expression=f'case{i}'),'choice') for i in range(len(expressions))]
def ambient(p,label='ambient'):
    g=grp(p,label,alpha=0);sub(g,'Variant',mode='AMBIENT',target='alpha',value=255);return g
def active(p,label='active'):
    g=grp(p,label,alpha=255);sub(g,'Variant',mode='AMBIENT',target='alpha',value=0);return g
def resource(id,label):strings[id]=label;return id
def config(p,id,label,default,options,kind='ListConfiguration'):
    c=sub(p,kind,id=id,displayName=resource(id,label),defaultValue=default)
    opts=[]
    for key,txt,*colors in options:
        args={'id':key,'displayName':resource(f'{id}_{key}',txt)}
        if colors:args['colors']=colors[0]
        sub(c,'ColorOption' if kind=='ColorConfiguration' else 'ListOption',**args)
        opts.append({'id':key,'label':txt,**({'colors':colors[0]} if colors else {})})
    settings.append({'id':id,'label':label,'type':kind,'default':default,'options':opts})
def txt(p,x,y,w,h,size,color,expression=None,literal=None,face='waymark_text',alpha=255):
    q=box(p,'PartText',x-w/2,y-h/2,w,h,alpha=alpha)
    t=sub(q,'Text',align='CENTER',ellipsis='TRUE',isAutoSize='TRUE')
    f=sub(t,'Font',family=face,size=size*2048/1434,letterSpacing=-.010);color_attr(f,'color',color)
    if expression is None:f.text=literal or '—'
    else:
        tpl=sub(f,'Template')
        if isinstance(expression, tuple):
            tpl.text=expression[0]
            for value in expression[1:]:sub(tpl,'Parameter',expression=value)
        else:
            tpl.text='%s';sub(tpl,'Parameter',expression=expression)
    return q
def img(p,res,x,y,size,color,angle=0,alpha=255):
    q=box(p,'PartImage',x-size/2,y-size/2,size,size,angle=angle,alpha=alpha);color_attr(q,'tintColor',color)
    sub(q,'Image',resource=res);return q
def icon(p,key,x,y,size,col,alpha=255):
    return img(p,'icon_'+key,x,y,size*1.25,col,alpha=alpha)
def draw(p,alpha=255,col=None):
    return box(p,'PartDraw',alpha=alpha,**({'tintColor':col} if col else {}))
def line(p,x1,y1,x2,y2,color,w,alpha=255,end=None,animate=False):
    pad=w/2+2
    # Dynamic horizontal marks have a known endpoint bound (the whole dial),
    # but only a thin vertical strip is needed rather than a full-screen layer.
    x=0 if end is not None else math.floor(min(x1,x2)-pad)
    y=math.floor(min(y1,y2)-pad)
    ww=480 if end is not None else math.ceil(max(x1,x2)+pad)-x
    hh=math.ceil(max(y1,y2)+pad)-y
    q=box(p,'PartDraw',x,y,ww,hh,alpha=alpha)
    l=sub(q,'Line',startX=x1-x,startY=y1-y,endX=x2-x,endY=y2-y)
    st=sub(l,'Stroke',thickness=w,cap='ROUND');color_attr(st,'color',color)
    if end is not None:tf(l,'endX',f'({end}) - {x}',animate)
    return q
def arc(p,cx,cy,r,lo,hi,color,w,alpha=255,direction='CLOCKWISE',end=None,animate=False):
    q=draw(p,alpha); ar=sub(q,'Arc',centerX=cx,centerY=cy,width=r*2,height=r*2,startAngle=lo,endAngle=hi,direction=direction)
    st=sub(ar,'Stroke',thickness=w,cap='ROUND');color_attr(st,'color',color)
    if end is not None:tf(ar,'endAngle',end,animate)
    return q
def dot(p,x,y,r,col,alpha=255):
    x0=math.floor(x-r-1);y0=math.floor(y-r-1)
    q=box(p,'PartDraw',x0,y0,math.ceil(x+r+1)-x0,math.ceil(y+r+1)-y0,alpha=alpha)
    f=sub(sub(q,'Ellipse',x=x-r-x0,y=y-r-y0,width=r*2,height=r*2),'Fill')
    color_attr(f,'color',col);return q
def pill(p,x,y,w,h,col,alpha=255,outline=False):
    x0=math.floor(x-w/2-2);y0=math.floor(y-h/2-2)
    q=box(p,'PartDraw',x0,y0,math.ceil(x+w/2+2)-x0,math.ceil(y+h/2+2)-y0,alpha=alpha)
    r=sub(q,'RoundRectangle',x=x-w/2-x0,y=y-h/2-y0,width=w,height=h,cornerRadiusX=h/2,cornerRadiusY=h/2)
    f=sub(r,'Stroke' if outline else 'Fill',**({'thickness':2} if outline else {}))
    color_attr(f,'color',col);return q
def polar(ang,r=219,cx=240,cy=240):
    a=math.radians(ang);return cx+r*math.sin(a),cy-r*math.cos(a)
def pair(p,key,x,y,text,color,ink=W,w=74,size=22,ambient_mode=False):
    # Concept's variable-width paired labels: fixed safe cell avoids overlap with adjacent fields.
    graphic=icon(p,key,x-w*.60,y,24,color,190 if ambient_mode else 255)
    txt(p,x+12,y,w,42,size,ink,expression=text,alpha=194 if ambient_mode else 255)
    return graphic
def clock(p,center=False,dim=False):
    g=grp(p,'time')
    for fmt,expr in [('hh:mm','[CONFIGURATION.leading] == "yes"'),('h:mm','[CONFIGURATION.leading] == "no"')]:
        q=show(g,expr)
        dc=box(q,'DigitalClock',0,0,480,480,alpha=212 if dim else 255)
        # Native local time. Fixed cap-height and tightly tracked original static font.
        t=box(dc,'TimeText',82 if center else 167,174 if center else 153,316 if center else 274,132,
              format=fmt,hourFormat='SYNC_TO_DEVICE',align='CENTER')
        sub(t,'Font',family='waymark_strong',size=78*2048/1434 if center else 72*2048/1434,color=A)
def slot(p,id,label,x,y,w,h,types,default='EMPTY',default_type='EMPTY',primary=None):
    q=box(p,'ComplicationSlot',0,0,480,480,slotId=id,displayName=resource('live_waymark_route' if id==0 else f'slot_{id}',label),supportedTypes=' '.join(types),isCustomizable='TRUE')
    bbox=box(q,'BoundingBox',x,y,w,h)
    policy={'defaultSystemProvider':default,'defaultSystemProviderType':default_type}
    if primary:policy.update(primaryProvider=primary,primaryProviderType='RANGED_VALUE')
    sub(q,'DefaultProviderPolicy',**policy)
    slots.append({'slot_id':str(id),'label':label,'supported_types':types,'geometry':{'x':'0','y':'0','width':'480','height':'480'},
        'bounds':{'type':'BoundingBox',**bbox.attrib},'default_policy':policy,'selectable':True})
    return {t:sub(q,'Complication',type=t) for t in types}
def split_modes(p,render,essential=True,same=False):
    render(active(p),False,False)
    g=ambient(p)
    if same:render(show(g,NORMAL),True,False)
    else:
        render(show(g,OVERVIEW),True,False)
        if essential:render(show(g,'[CONFIGURATION.aod] == "essential"'),True,True)
def battery(p,x,y,key,ink,value,frac,dim=False,ess=False):
    pair(p,key,x,y,value,ink,w=61,size=24 if not ess else 21,ambient_mode=dim)
    if not dim:
        line(p,x-40,y+32,x+40,y+32,ink,8,64)
        if frac is not None:
            valid=show(p,f'{frac} > 0')
            line(valid,x-40,y+32,x-40,y+32,ink,8,end=f'{x-40} + 80 * clamp({frac},0,1)',animate=True)
def ticks(p,side,color,frac=None):
    for j in range(15):
        ang=side*(39+j*3.3);a1=polar(ang,213);a2=polar(ang,225)
        q=line(p,*a1,*a2,color,6.7 if j%5==0 else 4.2,64)
        if frac:tf(q,'alpha',f'{j} < round(15 * clamp({frac},0,1)) ? 255 : 64')
def weather(p,dim=False):
    txt(p,238,283,98,48,22,W,expression=('%s %s','[DAY_OF_WEEK_S]','numberFormat("0", [DAY])'),alpha=194 if dim else 255)
    valid='[WEATHER.IS_AVAILABLE] && ![WEATHER.IS_ERROR]'
    branches=choose(p,[f'{valid} && [WEATHER.IS_DAY]',f'{valid} && ![WEATHER.IS_DAY]',f'!({valid})'])
    icon(branches[0],'sun',328,283,29,D,194 if dim else 255)
    icon(branches[1],'moon',328,283,29,D,194 if dim else 255)
    icon(branches[2],'therm',328,283,26,D,128)
    for i,q in enumerate(branches):
        txt(q,382,283,85,48,22,W,expression=('%s%s','numberFormat("0",[WEATHER.TEMPERATURE])','[WEATHER.TEMPERATURE_UNIT] == 1 ? "°C" : "°F"') if i<2 else '"—"',alpha=194 if dim else 255)
def compass_tile(p,dim=False):
    img(p,'hex_outline' if dim else 'hex_fill',99,236,145,A if dim else BG,120 if dim else 255)
    if not dim:
        for j in range(13):
            ang=-108+j*18
            line(p,*polar(ang,49,99,236),*polar(ang,47 if j%3 else 43,99,236),B,2.4 if j%3 else 3.5,125 if j%3 else 217)
def lower_track(p,frac,ink,alert,dim=False,available=True):
    # Native circular approximation of R2 parabola: radius 394.64 and sagitta 28;
    # maximum deviation < 0.3 dial units. Three styles share exactly the same data.
    for style in ('arc','line','chevrons'):
        q=show(p,f'[CONFIGURATION.track] == "{style}"')
        sw=2.5 if dim else 7
        if style=='arc':
            r=394.642857; cy=403-r; start=201.7156; end=158.2844
            arc(q,240,cy,r,start,end,W,sw,49,'COUNTER_CLOCKWISE')
            angle=f'{start} - ({start-end}) * clamp({frac},0,1)'
            # Endpoint and marker use the same native angular interpolation.
            if available:
                arc(show(q,f'{frac} > 0'),240,cy,r,start,start,ink,sw,255,'COUNTER_CLOCKWISE',angle,not dim)
                for j in range(23):
                    f=j/22
                    a=start-(start-end)*f
                    x,y=polar(a,r,240,cy)
                    z=show(q,f'{f:.6f} > clamp({frac},0,1) + 0.036')
                    x1,y1=polar(a,r-4.5,240,cy);x2,y2=polar(a,r+4.5,240,cy)
                    line(z,x1,y1,x2,y2,alert,2 if dim else 4)
                marker=grp(q,'arcStop',pivotX=.5,pivotY=cy/480)
                tf(marker,'angle',f'({angle}) - {start}',not dim)
                x,y=polar(start,r,240,cy);dot(marker,x,y,10.4,'#020505');dot(marker,x,y,6.4,W)
        else:
            x1,x2,y=108,372,390
            line(q,x1,y,x2,y,W,sw,49)
            if available:
                pos=f'{x1} + {x2-x1} * clamp({frac},0,1)'
                if style=='line':line(q,x1,y,x2,y,alert,sw)
                line(show(q,f'{frac} > 0'),x1,y,x1,y,ink,sw,end=pos,animate=not dim)
                if style=='chevrons':
                    for j in range(23):
                        f=j/22
                        z=show(q,f'{f:.6f} > clamp({frac},0,1) + .036')
                        img(z,'chevron',x1+(x2-x1)*f,y,10,alert,alpha=180 if dim else 255)
                marker=box(q,'Group',x1-11,y-11,22,22,name=n('lineStop'))
                tf(marker,'x',f'({pos})-11',not dim)
                dot(marker,11,11,10.4,'#020505');dot(marker,11,11,6.4,W)
def lower_badge(p,expr,col,dim=False):
    pill(p,240,347,153,48,col,255 if dim else 61,outline=dim)
    txt(p,240,347,138,43,18,col,expression=expr,alpha=215 if dim else 255)
def hourmin(expr):
    v=f'((({expr}) % 1440 + 1440) % 1440)'
    h=f'floor(({v}) / 60)'
    return (f'numberFormat("00", [IS_24_HOUR_MODE] ? {h} : (({h} + 11) % 12 + 1))',
            f'numberFormat("00", ({v}) % 60)')
def route_draw(p,dim=False):
    col=f'({SPARE} < 0 ? colorRgb(255,153,129) : {SPARE} == 0 ? colorRgb(255,219,120) : {A})'
    target=f'({SPARE} < 0 ? {NOW} + {WALK} : {NOW} + {SPARE})'
    hour,minute=hourmin(target)
    badge=('%s%s%s%s',f'{SPARE} < 0 ? "ETA " : {SPARE} == 0 ? "GO NOW" : "LEAVE "',
           f'{SPARE} == 0 ? "" : {hour}',f'{SPARE} == 0 ? "" : ":"',f'{SPARE} == 0 ? "" : {minute}')
    pair(p,'walk',104,344,('%sm',f'numberFormat("0",{WALK})'),B,w=58,size=22,ambient_mode=dim)
    pair(p,'time',376,344,('%s%sm',f'{SPARE} > 0 ? "+" : {SPARE} < 0 ? "−" : ""',f'numberFormat("0", abs({SPARE}))'),col,ink=col,w=65,size=22,ambient_mode=dim)
    lower_badge(p,badge,col,dim)
    lower_track(p,RATIO,B,col,dim)
    icon(p,'meet',135,435,24,B,190 if dim else 255)
    txt(p,253,435,192,40,19,W,expression=('%s:%s · Appointment',*hourmin(VAL)),alpha=194 if dim else 255)
def make():
    root=E.Element('WatchFace',width='480',height='480',clipShape='CIRCLE')
    sub(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL')
    sub(root,'Metadata',key='PREVIEW_TIME',value='16:37:00')
    u=sub(root,'UserConfigurations')
    config(u,'palette','Palette','tide',[(id,*v) for id,v in PALETTES.items()],'ColorConfiguration')
    config(u,'track','Departure track','arc',[('arc','Arc'),('line','Line'),('chevrons','Chevrons')])
    config(u,'aod','Always-on','overview',[('overview','Overview'),('essential','Essential'),('time','Time only')])
    config(u,'gradient','Background glow','on',[('on','On'),('off','Off')])
    config(u,'pulse','Pulse motion','on',[('on','Decorative pulse'),('off','Static')])
    config(u,'leading','Leading zero','yes',[('yes','Show'),('no','Hide')])
    flavors=sub(u,'Flavors',defaultValue='tide')
    flavor_options=[]
    for palette, (label,col) in PALETTES.items():
        bindings={x['id']:x['default'] for x in settings}
        bindings['palette']=palette
        bindings['track']={'solar':'chevrons','clay':'line','fog':'chevrons'}.get(palette,'arc')
        f=sub(flavors,'Flavor',id=palette,displayName=label,screenReaderText=resource(f'preset_{palette}',label))
        for k,v in bindings.items():sub(f,'Configuration',id=k,optionId=v)
        flavor_options.append({'id':palette,'label':label,'configurations':bindings})
    scene=sub(root,'Scene',backgroundColor='#000000')
    g=show(active(scene),'[CONFIGURATION.gradient] == "on"')
    for cx,cy,r,col,alpha in [(150,82,310,B,'28'),(338,422,286,A,'1D')]:
        d=draw(g,col=col);f=sub(sub(d,'Rectangle',x=0,y=0,width=480,height=480),'Fill',color='#FFFFFF')
        sub(f,'RadialGradient',centerX=cx,centerY=cy,radius=r,colors=f'#{alpha}FFFFFF #00FFFFFF',positions='0 1')
    aa=active(scene)
    pair(aa,'steps',179,54,'[STEP_COUNT]',B,w=68,size=19.6)
    ticks(aa,-1,B,'[STEP_PERCENT] / 100')
    battery(aa,130,114,'watch',B,'[BATTERY_PERCENT]','[BATTERY_PERCENT] / 100')
    heart=pair(aa,'heart',240,114,'clamp([HEART_RATE],0,240) > 0 ? numberFormat("0",clamp([HEART_RATE],0,240)) : "—"',D,w=54,size=24)
    # The pictogram alone breathes with a native animation, not a simulated measured ECG.
    for target in ('scaleX','scaleY'):
        tf(heart,target,'[CONFIGURATION.pulse] == "on" && clamp([HEART_RATE],0,240)>0 ? ([SECOND]%2==0 ? 1.12 : 1) : 1',True)
    img(aa,'pulse_line',240,146,92,D)
    clock(aa);weather(aa);compass_tile(aa)
    ab=ambient(scene)
    ao=show(ab,OVERVIEW)
    pair(ao,'steps',179,54,'[STEP_COUNT]',B,w=68,size=19.6,ambient_mode=True)
    battery(ao,130,114,'watch',B,'[BATTERY_PERCENT]',None,True)
    pair(ao,'heart',240,114,'clamp([HEART_RATE],0,240) > 0 ? numberFormat("0",clamp([HEART_RATE],0,240)) : "—"',D,w=54,size=24,ambient_mode=True)
    ae=show(ab,'[CONFIGURATION.aod] == "essential"')
    battery(ae,174,115,'watch',B,('%s%%','numberFormat("0",[BATTERY_PERCENT])'),None,True,True)
    av=show(ab,NORMAL);clock(av,dim=True);weather(av,True);compass_tile(av,True)
    clock(show(ab,'[CONFIGURATION.aod] == "time"'),True,True)
    # Route availability is published from the valid, typed complication branch only.
    # The reference has a default, so missing/stale/unassigned data cannot hide Daily.
    route=slot(scene,0,'Matched appointment walking estimate',85,321,310,84,['RANGED_VALUE','EMPTY'],primary='studio.sysrv.wearhyst/studio.sysrv.wearhyst.runtime.WaymarkRouteDataSource')
    q=show(route['RANGED_VALUE'],ROUTE_OK)
    gate=grp(q,'routeGate',alpha=255);ref(gate,'route_visible','alpha',0)
    split_modes(gate,lambda p,dim,ess:route_draw(p,dim),same=True)
    # Calories: optional native provider, no assumptions about a nonexistent built-in kcal source.
    c=slot(scene,1,'Daily calories',263,25,94,55,['RANGED_VALUE','SHORT_TEXT','EMPTY'])
    for t,r in c.items():
        def render(p,dim,ess,t=t):
            if ess:return
            read='numberFormat("0",clamp('+VAL+',0,100000))' if t=='RANGED_VALUE' else TEXT if t=='SHORT_TEXT' else '"—"'
            pair(p,'fire',303,54,read,A,w=60,size=19.6,ambient_mode=dim)
            if not dim:ticks(p,1,A,f'({VAL}-{LO}) / ({HI}-{LO})' if t=='RANGED_VALUE' else None)
        split_modes(r,render,False)
    phone=slot(scene,2,'Phone battery',306,86,90,72,['RANGED_VALUE','SHORT_TEXT','EMPTY'])
    for t,r in phone.items():
        def render(p,dim,ess,t=t):
            valid=f'{LO} == 0 && {HI} == 100 && {VAL} >= 0 && {VAL} <= 100'
            read=(f'{valid} ? numberFormat("0",{VAL}) : "—"' if t=='RANGED_VALUE' else TEXT if t=='SHORT_TEXT' else '"—"')
            battery(p,306 if ess else 350,115 if ess else 114,'phone',A,read,
                f'({valid} ? {VAL} / 100 : 0)' if t=='RANGED_VALUE' else None,dim,ess)
        split_modes(r,render)
    nav=slot(scene,3,'Distance or matched-route bearing',35,171,124,130,['RANGED_VALUE','SHORT_TEXT','EMPTY'])
    for t,r in nav.items():
        def render(p,dim,ess,t=t):
            # Heading is only rendered for a matching typed route data source and active paired route.
            if t=='RANGED_VALUE':
                valid=f'{LO} == -180 && {HI} == 180 && {TITLE} == "WM2" && {VAL} >= -180 && {VAL} <= 180 && textLength({TEXT})>0 && !({DAILY})'
                branch=show(p,valid)
                if dim:icon(branch,'pin',99,226,38,A,211)
                else:
                    arrow=grp(branch,'relativeHeading',pivotX=99/480,pivotY=227/480)
                    tf(arrow,'angle',VAL)
                    img(arrow,'arrow_main',99,227,64,A)
                    img(arrow,'arrow_shadow',99,227,64,'#000000',alpha=87)
                txt(branch,99,270,86,38,17.5,W,expression=TEXT,alpha=194 if dim else 255)
                branch=show(p,f'!({valid})');icon(branch,'walk',99,226,38,A,211 if dim else 255)
                txt(branch,99,270,86,38,17.5,W,literal='—',alpha=194 if dim else 255)
            else:
                icon(p,'walk',99,226,38,A,211 if dim else 255)
                txt(p,99,270,86,38,17.5,W,expression=TEXT if t=='SHORT_TEXT' else '"—"',alpha=194 if dim else 255)
        split_modes(r,render,same=True)
    act=slot(scene,4,'Active minutes',59,321,86,49,['RANGED_VALUE','SHORT_TEXT','EMPTY'])
    for t,r in act.items():
        def render(p,dim,ess,t=t):
            p=show(p,DAILY)
            valid=f'{LO} == 0 && {HI} > 0 && {VAL} >= 0'
            read=('%s%s',f'{valid} ? numberFormat("0",{VAL}) : "—"',f'{valid} ? "m" : ""') if t=='RANGED_VALUE' else TEXT if t=='SHORT_TEXT' else '"—"'
            pair(p,'walk',104,344,read,B,w=58,size=22,ambient_mode=dim)
            if t=='RANGED_VALUE':
                ready=show(p,valid)
                lower_badge(ready,('%s%s',f'{VAL} >= 60 ? "GOAL MET" : numberFormat("0",60-{VAL})',f'{VAL} >= 60 ? "" : "m TO GO"'),A,dim)
                lower_track(ready,f'clamp({VAL}/60,0,1)',A,A,dim)
                p=show(p,f'!({valid})')
            lower_badge(p,'"DAILY"',A,dim);lower_track(p,'0',A,A,dim,False)
        split_modes(r,render,same=True)
    floors=slot(scene,5,'Floors climbed',331,321,86,49,['SHORT_TEXT','RANGED_VALUE','EMPTY'])
    for t,r in floors.items():
        def render(p,dim,ess,t=t):
            read=TEXT if t=='SHORT_TEXT' else f'numberFormat("0",clamp({VAL},0,9999))' if t=='RANGED_VALUE' else '"—"'
            pair(show(p,DAILY),'climb',376,344,read,A,ink=A,w=64,size=22,ambient_mode=dim)
        split_modes(r,render,same=True)
    event=slot(scene,6,'Next event or sunset',128,412,224,40,['SHORT_TEXT','EMPTY'],'SUNRISE_SUNSET','SHORT_TEXT')
    for t,r in event.items():
        def render(p,dim,ess,t=t):
            # Independent event provider supplies a native label; never used to infer route pairing.
            q=show(p,DAILY)
            icon(q,'sunset',159,435,24,B,190 if dim else 255)
            txt(q,252,435,184,40,19,W,expression=('%s%s%s',TITLE,f'{TITLE} != "" ? " " : ""',TEXT) if t=='SHORT_TEXT' else '"—"',alpha=194 if dim else 255)

        split_modes(r,render,same=True)
    E.indent(root,space='  ')
    E.ElementTree(root).write(ROOT/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
    strings['app_name']='Waymark'
    s=E.Element('resources')
    for key,v in sorted(strings.items()):sub(s,'string',name=key).text=v
    E.indent(s,space='  ');E.ElementTree(s).write(ROOT/'res/values/strings.xml',encoding='utf-8',xml_declaration=True)
    ed={'id':'waymark','name':'Waymark','settings':settings,'complication_slots':slots,'flavors':{'default':'tide','options':flavor_options}}
    (ROOT/'source/editor-metadata.json').write_text(json.dumps(ed,indent=2)+'\n')
if __name__=='__main__':make()
