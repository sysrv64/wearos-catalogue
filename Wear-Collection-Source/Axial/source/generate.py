#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Axial WFF 2 scene. Fixed geometry from the original 480-unit Canvas design.
The date/time and all field values are native device sources. No sampled live frames.
"""
from pathlib import Path
from xml.etree import ElementTree as E
import json, math
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
SIZE=480
NAMES=['Iris','Snow','Mint','Solar','Lilac','Rose']
THEMES=[
    ['#b4c5ff','#c0caff','#a3e5fc'],['#f4f4f6','#c1c4c9','#e9e9ef'],
    ['#a2f4d6','#b6d5d0','#ffcb99'],['#ffd293','#ffc6a2','#fff1c6'],
    ['#e8beff','#c5b0ee','#ffb3d2'],['#ffabc0','#f2b1bd','#ffd1ab']]
SWATCHES=['#ffffff','#b8bdc6','#ff6575','#ff775a','#fd9144','#ff987f',
'#ffbd69','#ffd760','#ffac63','#ffd293','#ffed9d','#e1fb92','#ffd878',
'#a2f4d6','#80efba','#a5de83','#73c887','#51c998','#c3fc68','#8bccfd',
'#58e1d2','#65babd','#73affb','#9bdbea','#6fa0ea','#83fbfc','#b4c5ff',
'#c2f1e5','#b5dcff','#a3e5fc','#ad99ff','#bca4ef','#cd93ed','#c5b0ee',
'#e8beff','#e0b4fc','#ffb3f9','#ff79b8','#ffabc0','#ff93db']
FIELD_KEYS=['top_left','top_right','bottom_left','bottom_right','west']
FIELD_NAMES=['Top left','Top right','Bottom left','Bottom right','West']
FIELD_OPTIONS=[('none','None'),('steps','Steps'),('heart','Heart rate'),('battery','Battery'),
               ('sky','Weather'),('date','Calendar'),('zone','Time zone'),('alarm','Alarm provider'),
               ('goal','Stand goal provider'),('provider','Choose complication')]
COLOR_KEYS=['minutes_color','seconds_color','fields_color']
MIN='[CONFIGURATION.minutes_color.0]'; SEC='[CONFIGURATION.seconds_color.0]'; FLD='[CONFIGURATION.fields_color.0]'
SETTINGS=[]
SLOTS=[]
STRINGS={'app_name':'Axial'}
SERIAL=0

def f(v): return str(round(v,4)) if isinstance(v,float) else str(v)
def add(parent, tag, **kwargs):
    child=E.SubElement(parent,tag,{k:f(v) for k,v in kwargs.items()})
    return child
def box(parent, tag, x=0,y=0,w=480,h=480,**kwargs):
    return add(parent,tag,x=round(x),y=round(y),width=round(w),height=round(h),**kwargs)
def group(parent, name=None,x=0,y=0,w=480,h=480,**kwargs):
    global SERIAL
    SERIAL+=1
    return box(parent,'Group',x,y,w,h,name=name or f'G{SERIAL}',**kwargs)
def config(key):return f'[CONFIGURATION.{key}]'
def eq(key,value):return f'{config(key)} == "{value}"'
def ne(key,value):return f'{config(key)} != "{value}"'
def allof(*terms):return '('+' && '.join(f'({x})' for x in terms)+')'
def anyof(*terms):return '('+' || '.join(f'({x})' for x in terms)+')'
def select(when,yes,no):return f'(({when}) ? ({yes}) : ({no}))'
def transform(p,target,value,animation=None):
    t=add(p,'Transform',target=target,value=value)
    if animation:
        duration,direction,interp=animation
        if direction:
            add(t,'Animation',duration=duration,angleDirection=direction,interpolation=interp)
        else:
            add(t,'Animation',duration=duration,interpolation=interp)
    return t
def variant(p,target,value):return add(p,'Variant',mode='AMBIENT',target=target,value=value)
def hide_unless(p, test):
    transform(p,'alpha',select(test,255,0))
def conditional(parent, branches, default=None,w=480,h=480):
    """One render tree per branch; static config branches eliminate unused animations."""
    c=add(parent,'Condition'); ex=add(c,'Expressions')
    for i,(pred,draw) in enumerate(branches):
        k=f'b{i}';add(ex,'Expression',name=k).text=pred
        b=add(c,'Compare',expression=k);draw(group(b,w=w,h=h))
    if default:
        default(group(add(c,'Default'),w=w,h=h))
    return c
def only(parent,test,draw,w=480,h=480):
    return conditional(parent,[(test,draw)],w=w,h=h)

def setting(u,key,label,default,opts,kind='ListConfiguration'):
    STRINGS[key]=label
    node=add(u,kind,id=key,displayName=key,defaultValue=default)
    meta={'id':key,'label':label,'type':kind,'default':default,'options':[]}
    for opt in opts:
        i,label,*colors=opt
        res=key+'_'+i;STRINGS[res]=label
        attrs={'id':i,'displayName':res}
        m={'id':i,'label':label}
        if colors:
            attrs['colors']=colors[0].upper();m['colors']=attrs['colors']
        add(node,'ColorOption' if kind=='ColorConfiguration' else 'ListOption',**attrs)
        meta['options'].append(m)
    SETTINGS.append(meta)
def switch(u,key,label,default='on'):setting(u,key,label,default,[('on','On'),('off','Off')])
def options(u):
    for j,key in enumerate(COLOR_KEYS):
        values=[]
        # Every authored 40-swatch color and each exact flavor-specific shade.
        for i,name in enumerate(NAMES):values.append((f'flavor{i}',name,THEMES[i][j]))
        values.extend((f'c{i:02}',k.upper(),k) for i,k in enumerate(SWATCHES))
        setting(u,key,['Minutes color','Seconds color','Fields color'][j],'flavor0',values,'ColorConfiguration')
    setting(u,'window','Reading window','split',[('split','Split'),('outline','Outline'),('taper','Taper')])
    setting(u,'seconds_mode','Seconds style','standard',[('standard','Standard'),('compact','Compact'),('marks','Marks only')])
    setting(u,'indices','Indices','all',[('all','All'),('major','Major'),('none','None')])
    setting(u,'ambient_layout','Always-on layout','numbers',[('numbers','Numbers'),('full','Full dial'),('indices','Indices'),('time','Time only')])
    setting(u,'time_format','Time format','24',[('24','24-hour'),('12','12-hour'),('device','Device setting')])
    for k,label in [('leading','Leading zero'),('smooth','Smooth movement'),('transfer','Transfer dot'),
                    ('empty_tracks','Empty tracks'),('short_aod','Short AOD window'),('ambient_fields','AOD fields')]:
        switch(u,k,label)
    for key,label in zip(FIELD_KEYS,FIELD_NAMES):setting(u,key,label,'none',FIELD_OPTIONS)
    # Real native Flavors are WFF2+. They set all relevant controls atomically.
    # Their child Configuration IDs point to the independent native editor settings.
    base={s['id']:s['default'] for s in SETTINGS}
    flavors=add(u,'Flavors',defaultValue='iris')
    rows=[
        {},
        {'window':'outline','time_format':'12'},
        {'seconds_mode':'compact',**dict(zip(FIELD_KEYS,['steps','heart','battery','sky','date']))},
        {'seconds_mode':'marks','window':'taper','west':'date'},
        {'seconds_mode':'compact','indices':'major','window':'taper'},
        {'window':'outline',**dict(zip(FIELD_KEYS,['steps','heart','battery','sky','date']))},
    ]
    output=[]
    for i,(name,overrides) in enumerate(zip(NAMES,rows)):
        ident=name.lower();label='preset_'+ident;STRINGS[label]=name
        cfg={**base,**overrides,**{k:f'flavor{i}' for k in COLOR_KEYS}}
        ff=add(flavors,'Flavor',id=ident,displayName=name,screenReaderText=label)
        for k,v in cfg.items():add(ff,'Configuration',id=k,optionId=v)
        output.append({'id':ident,'label':name,'settings':cfg,'icon':f'ax_flavor_{i}'})
    return {'default':'iris','options':[{'id':x['id'],'label':x['label'],'configurations':x['settings']} for x in output]}

def text(parent,cx,cy,w,h,cap,ink,expr=None,literal=None,family='ax_text',track=0,angle=0):
    node=box(parent,'PartText',cx-w/2,cy-h/2,w,h,angle=angle)
    t=add(node,'Text',align='CENTER',maxLines=1,ellipsis='FALSE')
    # Source glyphs have a 1434/2048 cap height. Ink remains the approved color.
    props={'family':family,'size':cap*2048/1434,'color':ink}
    if track:props['letterSpacing']=track/2048
    font=add(t,'Font',**props)
    if expr is not None:
        exprs=list(expr) if isinstance(expr,(tuple,list)) else [expr]
        tpl=add(font,'Template');tpl.text='%s'*len(exprs)
        for expression in exprs:add(tpl,'Parameter',expression=expression)
    else: font.text=literal
    return node

def image(parent,cx,cy,w,h,resource,color=None,alpha=None,angle=0):
    atr={'angle':angle}
    if color:atr['tintColor']=color
    if alpha is not None:atr['alpha']=alpha
    p=box(parent,'PartImage',cx-w/2,cy-h/2,w,h,**atr);add(p,'Image',resource=resource);return p
def line(parent,x1,y1,x2,y2,color,thickness=1,alpha=None):
    pd=box(parent,'PartDraw',alpha=alpha) if alpha is not None else box(parent,'PartDraw')
    l=add(pd,'Line',startX=x1,startY=y1,endX=x2,endY=y2)
    add(l,'Stroke',color=color,thickness=thickness,cap='ROUND');return pd

def dot(parent,cx,cy,r,color,outline=0,alpha=None):
    pd=box(parent,'PartDraw',cx-r-3,cy-r-3,2*r+6,2*r+6,**({'alpha':alpha} if alpha is not None else {}))
    d=add(pd,'Ellipse',x=3,y=3,width=2*r,height=2*r)
    if outline:add(d,'Stroke',color=color,thickness=outline)
    else:add(d,'Fill',color=color)
    return pd,d

def ramp(t,a,b):
    q=f'clamp((({t})-({a}))/({b-a}),0,1)'
    return f'({q}*{q}*(3-2*{q}))'
def absolute_angle(phase,j):
    return f'abs(((({phase})-{j})*6+540)%360-180)'
def fade(phase,j,r,a,b,left=False):
    delta=absolute_angle(phase,j)
    arc=f'({delta}*{math.pi*r/180:.7f})'
    if left:arc=f'((180-{delta})*{math.pi*r/180:.7f})'
    return ramp(arc,a,b)

EXTRA=anyof(*(ne(k,'none') for k in FIELD_KEYS[:4]))
SMALL=eq('seconds_mode','compact')
RICH=anyof(SMALL,EXTRA)
LEFT=ne('west','none')
SMOOTH=eq('smooth','on')
TRANSFER=eq('transfer','on')
# Millisecond sources only for phase/timing that cannot be recovered from second targets:
# true readout alignment and a short motion window. No expression DAG or per-frame images.
OUTER_PHASE='[SECOND_MILLISECOND]'
# The native animation starts 360ms before the minute boundary. Its target remains
# unchanged at rollover; unlike animating [MINUTE] alone it doesn't trail the readout.
INNER_TARGET='(([MINUTE]+([SECOND_MILLISECOND] >= 59.64 ? 1 : 0)) % 60)'
INNER_PHASE=f'([MINUTE]+{ramp("[SECOND_MILLISECOND]",59.64,60)})'
SECOND_TARGET='(([SECOND]+1)%60)'
MOVE_SECOND=(1,'CLOCKWISE','LINEAR')
MOVE_MINUTE=(.36,'CLOCKWISE','EASE_IN_OUT')

def phase_expr(outer, ambient, smooth):
    if outer:
        if ambient:return '0','0',None
        if smooth:return '[SECOND]','[SECOND]',MOVE_SECOND
        return '[SECOND]','[SECOND]',None
    if ambient or not smooth:return '[MINUTE]','[MINUTE]',None
    return INNER_TARGET,INNER_PHASE,MOVE_MINUTE

def ring(parent,outer,layout,ambient,smooth):
    """One native rotor + two batched mark layers + 12 upright labels.
    Stationary aperture fades are small static alpha masks. Outer ticks,
    zero marker, and upright labels share one synchronized [SECOND] target
    with native linear interpolation so text never drifts from the scale.
    """
    small=layout=='compact'; rich=layout!='plain'; extra=layout=='rich'
    r=(213 if small else 198 if extra else 194) if outer else (108 if rich else 120)
    edge=229 if outer else 142 if rich else 159
    color=SEC if outer else MIN
    phase,actual,anim=phase_expr(outer,ambient,smooth)
    use_sweep=False
    tick_parent=group(parent,'SweepTickLayer') if use_sweep else None
    g=group(parent,f'Rotor{int(outer)}_{layout}_{int(ambient)}_{int(smooth)}')
    if not (outer and ambient):transform(g,'angle',f'({phase})*6',anim)
    show_ticks=anyof(eq('ambient_layout','full'),eq('ambient_layout','indices')) if ambient else anyof(ne('indices','none'),eq('seconds_mode','marks')) if outer else ne('indices','none')
    show_numbers=anyof(eq('ambient_layout','numbers'),eq('ambient_layout','full')) if ambient and not outer else '0 == 1' if ambient else ne('seconds_mode','marks') if outer else '1 == 1'
    allmarks=anyof(eq('indices','all'),allof(eq('indices','none'),eq('seconds_mode','marks'))) if outer else eq('indices','all')
    if ambient:allmarks=ne('indices','major')
    def mark_asset(p,asset):
        if use_sweep:
            clock=box(p,'AnalogClock')
            hand=box(clock,'SecondHand',resource=asset,tintColor=color,pivotX=.5,pivotY=.5)
            add(hand,'Sweep',frequency='15')
        else:image(p,240,240,480,480,asset,color)
    def marks(p,major):
        asset=('ax_marks_outer' if outer else 'ax_marks_inner')+'_'+layout+('_major' if major else '_minor')
        if outer and small and not ambient:
            if major:only(p,eq('indices','major'),lambda q:mark_asset(q,'ax_compact_major'))
            else:mark_asset(p,'ax_compact_minor')
        else:mark_asset(p,asset)
    only(tick_parent if use_sweep else g,show_ticks,lambda p:(marks(p,True),only(p,allmarks,lambda q:marks(q,False))))
    if not ambient:
        def zmark(p):
            image(p,240+edge-6,240,24,24,'ax_zero',color)
            dot(p,240+edge-3,240,2.6,'#000000')
        only(g,allof(show_ticks,TRANSFER),zmark)
    # Stationary fade sprites are restricted to the tick band; label opacity
    # follows the approved per-label aperture math and never cuts glyphs apart.
    mask='ax_aperture_'+('outer' if outer else 'inner')+'_'+layout
    if outer and ambient:only(parent,eq('short_aod','off'),lambda p:image(p,400,240,160,180,mask))
    else:image(parent,400,240,160,180,mask)
    if not outer:
        test=allof(LEFT,eq('ambient_fields','on')) if ambient else LEFT
        only(parent,test,lambda p:image(p,80,240,160,180,mask,angle=180))
    labels_group=group(parent,'UprightLabels')
    if not (outer and ambient):transform(labels_group,'angle',f'({phase})*6',anim)
    def labels(p):
        for j in range(0,60,5):
            a=-j*math.pi/30
            w=(28 if small else 30 if extra else 32) if outer else (30 if rich else 33)
            ht=(16 if small else 17.5 if extra else 19) if outer else (18 if rich else 19.5)
            cx=240+math.cos(a)*r;cy=240+math.sin(a)*r
            def letter(q,ink,base):
                node=text(q,cx,cy,w+4,ht*1.9,ht,ink,literal=f'{j:02}')
                if not (outer and ambient):
                    inverse=(anim[0],'COUNTER_CLOCKWISE',anim[2]) if anim else None
                    transform(node,'angle',f'-({phase})*6',inverse)
                fx=fade(actual,j,r,52 if outer else 51,67 if outer else 63)
                lx='1' if outer else select(allof(LEFT,eq('ambient_fields','on')) if ambient else LEFT,fade(actual,j,r,45,56,True),1)
                alpha_anim=(anim[0],None,anim[2]) if (outer and smooth and not ambient) else None
                transform(node,'alpha',f'round({base}*({fx})*({lx}))',alpha_anim)
            if j==0:
                conditional(p,[(TRANSFER,lambda q:letter(q,color,255))],lambda q:letter(q,SEC if outer else '#C4C8D3',230 if outer else 237))
            else:letter(p,SEC if outer else '#C4C8D3',230 if outer else 237)
    only(labels_group,show_numbers,labels)
    return g

def rotor_layout(parent,outer,ambient):
    def draw_layout(p,layout):
        if ambient:ring(p,outer,layout,True,False)
        else:conditional(p,[(SMOOTH,lambda q:ring(q,outer,layout,False,True))],lambda q:ring(q,outer,layout,False,False))
    conditional(parent,[(SMALL,lambda p:draw_layout(p,'compact')),(EXTRA,lambda p:draw_layout(p,'rich'))],
                lambda p:draw_layout(p,'plain'))

def gate(parent,ambient):
    if ambient:
        conditional(parent,[(eq('short_aod','on'),lambda p:image(p,356,240,94,72,'ax_gate_short',MIN)),
                            (eq('window','taper'),lambda p:image(p,388,240,170,80,'ax_gate_edge',MIN))],
                    lambda p:image(p,390,240,166,76,'ax_gate_outline',MIN))
    else:
        def split(p):
            image(p,390,240,164,80,'ax_gate_sec',SEC,alpha=52)
            image(p,356,240,96,80,'ax_gate_min',MIN)
        conditional(parent,[(eq('window','split'),split),(eq('window','taper'),lambda p:image(p,388,240,170,80,'ax_gate_edge',MIN))],
                    lambda p:image(p,390,240,166,76,'ax_gate_outline',MIN))
    def minute(p,solid=False,outline=False):
        ink='#080B10' if solid else '#F7F8FF' if outline else MIN
        node=text(p,357 if outline else 356,240,70,70,37 if solid else 38,ink,expr='[MINUTE_Z]',family='ax_strong' if solid else 'ax_main',track=-26)
        node.set('name','MinuteReading')
    branches=[] if ambient else [(eq('window','split'),lambda p:minute(p,solid=True))]
    branches.append((eq('window','outline'),lambda p:minute(p,outline=True)))
    conditional(parent,branches,lambda p:minute(p))
    if not ambient:
        def secs(p):
            def reading(q,size):
                node=text(q,436,240,49,50,size,SEC,expr='[SECOND_Z]');node.set('name','SecondReading')
            conditional(p,[(eq('window','taper'),lambda q:reading(q,22))],lambda q:reading(q,24))
            only(p,eq('window','outline'),lambda q:dot(q,402,240,3.2,MIN))
        only(parent,ne('seconds_mode','marks'),secs)
        only(parent,eq('seconds_mode','marks'),lambda p:line(p,414,240,455,240,MIN,3.3,171))
    else:only(parent,eq('short_aod','off'),lambda p:line(p,414,240,455,240,MIN,3.3,171))

def hour(parent,ambient):
    hour24=anyof(eq('time_format','24'),allof(eq('time_format','device'),'[IS_24_HOUR_MODE]'))
    h=select(hour24,'[HOUR_0_23]','[HOUR_1_12]')
    hz=select(hour24,'[HOUR_0_23_Z]','[HOUR_1_12_Z]')
    expression=select(eq('leading','on'),hz,f'numberFormat("0", {h})')
    ink='#D8DBE3' if ambient else '#F6F7FF'
    letters=json.loads((ROOT/'source/concept/letters.json').read_text())['main']
    def width(value,leading):
        chars=f'{value:02}' if leading else str(value)
        glyphs=[letters[c] for c in chars]
        return sum(g[2]-64 for g in glyphs)+64-glyphs[0][1][0]-glyphs[-1][2]+glyphs[-1][1][2]
    def fitted(p,cap,max_width):
        node=text(p,240,240,165,144,cap,ink,expr=expression,family='ax_main',track=-64)
        node.set('name','HourReading')
        for leading in (True,False):
            fits=[max_width/(width(i,leading)*cap/1434) for i in range(24)]
            expr='1'
            for i,factor in reversed(list(enumerate(fits))):
                if factor<1:expr=select(f'{h} == {i}',f'{factor:.6f}',expr)
            if leading:with_zero=expr
            else:without_zero=expr
        transform(node,'scaleX',select(eq('leading','on'),with_zero,without_zero))
    conditional(parent,[(RICH,lambda p:fitted(p,76,111))],lambda p:fitted(p,80,117))

def smoothstep(value,a,b):
    q=max(0,min(1,(value-a)/(b-a)))
    return q*q*(3-2*q)

def transfer_point(offset,gate,to_hour):
    """Exact continuous path from the supplied concept's carry()."""
    q=smoothstep(offset,-1.35,0);tip=77 if to_hour else 159
    x=225+(tip-225)*q
    if gate=='taper':y=-25-12*smoothstep(x,184,136)
    elif gate=='outline':y=-34
    else:y=-37+12*smoothstep(x,210,225)+6*smoothstep(x,145,160)*(1-smoothstep(x,160,176))
    if to_hour:y+=(abs(y)-13)*smoothstep(x,106,77)
    return x,y

def bounded_path(gate,to_hour,axis,error=.22):
    """Adaptive piecewise scalar interpolation of the authored path.
    A binary selector tests at most O(log N) boundaries and one linear segment.
    No giant nested repeated x(t) formula; error is bounded on millisecond samples.
    """
    pts=[(-1.35+i*.001,transfer_point(-1.35+i*.001,gate,to_hour)[axis]) for i in range(1351)]
    def rec(a,b):
        ta,ya=pts[a];tb,yb=pts[b]
        e,j=max(((abs(y-(ya+(yb-ya)*(t-ta)/(tb-ta))),i) for i,(t,y) in enumerate(pts[a+1:b],a+1)),default=(0,a))
        return rec(a,j)[:-1]+rec(j,b) if e>error and a<j<b else [pts[a],pts[b]]
    return rec(0,len(pts)-1)

def path_expr(points,t):
    def rec(a,b):
        ta,va=points[a];tb,vb=points[b]
        if b-a==1:return f'({va:.5f}+({(vb-va)/(tb-ta):.8f})*(({t})-({ta:.5f})))'
        mid=(a+b)//2
        return select(f'{t} < {points[mid][0]:.5f}',rec(a,mid),rec(mid,b))
    return rec(0,len(points)-1)

def transfer_dot(parent):
    # Phase-coupled transfer motion exists only during 1.87s each minute.
    phase='[SECOND_MILLISECOND]'
    active=allof(TRANSFER,anyof(f'{phase} >= 58.65',f'{phase} <= 0.52'))
    def path(p,gate,to_hour):
        offset=select(f'{phase} > 30',f'{phase}-60',phase)
        clamped=f'clamp({offset},-1.35,0)'
        q=ramp(offset,-1.35,0);u=ramp(offset,0,.52)
        x=path_expr(bounded_path(gate,to_hour,0),clamped)
        y=path_expr(bounded_path(gate,to_hour,1),clamped)
        strength=f'{ramp(offset,-1.35,-1.04)}*(1-({u}))'
        g=group(p,'Transfer',w=32,h=32)
        transform(g,'x',f'224+({x})');transform(g,'y',f'224+({y})')
        transform(g,'alpha',f'round(255*({strength}))')
        def circle(p,color,diameter,outline=0,alpha=None):
            node=box(p,'PartDraw',0,0,32,32)
            if alpha:transform(node,'alpha',alpha)
            d=add(node,'Ellipse',x=0,y=0,width=16,height=16)
            if outline:add(d,'Stroke',color=color,thickness=outline)
            else:add(d,'Fill',color=color)
            transform(d,'width',diameter);transform(d,'height',diameter)
            transform(d,'x',f'16-({diameter})/2');transform(d,'y',f'16-({diameter})/2')
        circle(g,'#000000','14.8')
        for tone,test in [(SEC,f'{q}<0.53'),(MIN,f'{q}>=0.53')]:
            def bead(b,tone=tone):
                circle(b,tone,f'(9.4+3.1*sin(3.14159265*{q}))')
                if tone==MIN:
                    circle(b,tone,f'12+14*{u}',2.1,f'round(255*(1-{u})*({offset}>0 ? 1 : 0))')
            only(g,test,bead,w=32,h=32)
    to_hour=anyof(allof(f'{phase} > 30','[MINUTE] == 59'),allof(f'{phase} < 1','[MINUTE] == 0'))
    def selection(p):
        branches=[]
        for gate in ('split','outline','taper'):
            for h in (False,True):
                condition=allof(eq('window',gate),to_hour if h else f'!({to_hour})')
                branches.append((condition,lambda q,gate=gate,h=h:path(q,gate,h)))
        conditional(p,branches)
    only(parent,active,selection)

# Native local device health values are shown only when valid. WFF 2 weather
# source availability varies by device; a provider slot handles it instead of
# shipping the concept's sample reading on devices without the API.
def metric_values(key):
    values={
        'steps':('ax_steps',select('[STEP_COUNT] >= 0','numberFormat("0", [STEP_COUNT])','"--"'),'clamp([STEP_PERCENT]/100,0,1)'),
        'heart':('ax_heart',select('[HEART_RATE] > 0','numberFormat("0", round([HEART_RATE]))','"--"'),None),
        'battery':('ax_battery',(select('[BATTERY_PERCENT] >= 0','numberFormat("0", [BATTERY_PERCENT])','"--"'),select('[BATTERY_PERCENT] >= 0','"%"','""')),'clamp([BATTERY_PERCENT]/100,0,1)'),
        'date':(None,'[DAY_Z]',None),
        'sky':('ax_sky',(select('[WEATHER.IS_AVAILABLE]','numberFormat("0", [WEATHER.TEMPERATURE])','"--"'),select('[WEATHER.IS_AVAILABLE]',select('[WEATHER.TEMPERATURE_UNIT] == 1','"°C"',select('[WEATHER.TEMPERATURE_UNIT] == 2','"°F"','"°"')),'""'),select(allof('[WEATHER.IS_AVAILABLE]','[WEATHER.IS_ERROR]'),'"!"','""')),None),
        'zone':(None,'[TIMEZONE_OFFSET_DST]',None),
    }
    return values.get(key)

def arc(parent,cx,cy,rad,start,end,color,thick,alpha=255,progress=None):
    # Arc angles are measured from 12 o'clock; the prototype uses +x as zero.
    pd=box(parent,'PartDraw',alpha=alpha)
    a=add(pd,'Arc',centerX=cx,centerY=cy,width=rad*2,height=rad*2,startAngle=start+90,endAngle=end+90)
    add(a,'Stroke',color=color,thickness=thick,cap='ROUND')
    if progress:transform(a,'endAngle',f'{start+90}+{end-start}*({progress})')
    return pd

def field_geometry(i,rad):
    a=[-135,-45,135,45][i];upper=i<2;right=i%2==1
    sign=1 if upper==right else -1
    mid=a-sign*math.degrees(.27);start=a+sign*math.degrees(.484)
    end=mid+sign*math.degrees(.51);lo=min(start,end);hi=max(start,end)
    top=1 if upper else -1
    return a,mid,lo,hi,top

def polar(a,r):return 240+math.cos(math.radians(a))*r,240+math.sin(math.radians(a))*r

def field_content(p,i,k,rad):
    vals=metric_values(k)
    if not vals:return
    icon,res,progress=vals
    if i==4:
        cx=240-(112 if rad==174 else 121)
        if k=='date':text(p,cx,225,66,32,15,FLD,expr='subText("SUNMONTUEWEDTHUFRISAT",([DAY_OF_WEEK]-1)*3,[DAY_OF_WEEK]*3)')
        elif k=='zone':text(p,cx,225,66,32,15,FLD,literal='UTC')
        elif icon:image(p,cx,224,21,21,icon,FLD)
        text(p,cx,252,75,48,23,FLD,expr=res,family='ax_strong')
        return
    a,mid,lo,hi,top=field_geometry(i,rad)
    def indicators(g):
        arc(g,240,240,rad,lo,hi,FLD,5.7,alpha=71)
        if progress:
            arc(g,240,240,rad,lo,hi,FLD,5.7,progress=progress)
            # Native progress endpoint. Sensor updates are independent of clock rate.
            px,py=polar(lo,rad);node,_=dot(g,px,py,5.5,FLD)
            transform(node,'x',f'240+{rad}*cos(({lo}+{hi-lo}*({progress}))*0.01745329252)-8.5')
            transform(node,'y',f'240+{rad}*sin(({lo}+{hi-lo}*({progress}))*0.01745329252)-8.5')
    if progress:indicators(p)
    else:only(p,eq('empty_tracks','on'),indicators)
    # Glyph and value share an almost tangential line. The central angle changes
    # only with the chosen style, not at frame rate.
    def reading(g,center):
        value_width={'steps':46,'heart':24,'battery':35,'sky':43,'date':24,'zone':35}.get(k,35)
        left_size=32 if k in ('date','zone') else 21
        ico_angle=center+math.degrees(top*(-(5+value_width)/2)/rad); val_angle=center+math.degrees(top*(left_size+5)/2/rad)
        x,y=polar(ico_angle,rad);u,v=polar(val_angle,rad)
        angle=ico_angle+top*90
        if k=='date':text(g,x,y,38,28,12.5,FLD,expr='subText("SUNMONTUEWEDTHUFRISAT",([DAY_OF_WEEK]-1)*3,[DAY_OF_WEEK]*3)',angle=angle)
        elif k=='zone':text(g,x,y,35,26,12.5,FLD,literal='UTC',angle=angle)
        elif icon:image(g,x,y,20,20,icon,FLD,angle=angle)
        value=text(g,u,v,56,33,16.5,FLD,expr=res,angle=val_angle+top*90)
        if k=='steps':transform(value,'scaleX',select('[STEP_COUNT] >= 100000',.67,select('[STEP_COUNT] >= 10000',.8,1)))
    if progress:reading(p,mid)
    else:conditional(p,[(eq('empty_tracks','on'),lambda q:reading(q,mid))],lambda q:reading(q,a))

def fields(parent,ambient):
    def show(p):
        for i,key in enumerate(FIELD_KEYS):
            def by_radius(q,rad,i=i,key=key):
                branches=[(eq(key,k),lambda r,k=k:field_content(r,i,k,rad)) for k in ('steps','heart','battery','sky','date','zone')]
                if i<4:
                    a=[-135,-45,135,45][i]
                    branches.append((allof(eq(key,'none'),EXTRA,eq('empty_tracks','on')),lambda r:arc(r,240,240,rad,a-math.degrees(.5),a+math.degrees(.5),FLD,4.5,74)))
                conditional(q,branches)
            conditional(p,[((RICH if i==4 else SMALL),lambda q:by_radius(q,174))],lambda q:by_radius(q,162))
    if ambient:only(parent,eq('ambient_fields','on'),show)
    else:show(parent)

def slots(scene):
    """Five user-selectable providers; EMPTY is explicit, never a fake value.
    Native direct fields are optional; select Choose complication / alarm or goal
    provider to use externally supplied data in that exact lane.
    """
    for i,key in enumerate(FIELD_KEYS):
        if i==4:
            x,y,w,h=79,197,84,86;angle=0
        else:
            a=[-135,-45,135,45][i]; cx,cy=polar(a,167)
            x,y,w,h=round(cx-44),round(cy-25),88,50
            angle=a+(90 if i<2 else -90)
        name=f'provider_{key}';STRINGS[name]=FIELD_NAMES[i]+' complication'
        types=['SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY']
        s=box(scene,'ComplicationSlot',x,y,w,h,angle=angle,slotId=i+1,displayName=name,supportedTypes=' '.join(types),isCustomizable='TRUE')
        add(s,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
        add(s,'BoundingBox',x=0,y=0,width=w,height=h)
        enabled=anyof(eq(key,'provider'),eq(key,'alarm'),eq(key,'goal'))
        for t in types:
            comp=add(s,'Complication',type=t)
            # Keep even provider-backed fields as native native slot scenes.
            # Ambient visibility controlled by outer slot Variant on alpha.
            def draw(p,t=t):
                if t=='EMPTY':
                    text(p,w/2,h/2,w-8,h-4,17 if i<4 else 22,FLD,literal='--')
                elif t=='MONOCHROMATIC_IMAGE':
                    image(p,w/2,h/2,24,24,'[COMPLICATION.MONOCHROMATIC_IMAGE]',FLD)
                else:
                    text(p,w/2,h/2,w-6,h-4,17 if i<4 else 22,FLD,expr='[COMPLICATION.TEXT]',family='SYNC_TO_DEVICE')
            only(comp,enabled,draw,w=w,h=h)
        # Variant alpha when field has been disabled in ambient mode. Direct
        # active field settings still take precedence over provider rendering.
        variant(s,'alpha',select(eq('ambient_fields','on'),255,0))
        SLOTS.append({'slot_id':str(i+1),'label':STRINGS[name],'supported_types':types,
          'geometry':{k:str(v) for k,v in [('x',x),('y',y),('width',w),('height',h)]},
          'bounds':{'type':'BoundingBox','x':'0','y':'0','width':str(w),'height':str(h)},
          'default_policy':{'defaultSystemProvider':'EMPTY','defaultSystemProviderType':'EMPTY'},'selectable':True})

def write_xml(p,e):
    E.indent(e,space='  ');p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(E.tostring(e,encoding='unicode')+'\n',encoding='utf-8')

def main():
    root=E.Element('WatchFace',width='480',height='480',clipShape='CIRCLE')
    add(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL')
    add(root,'Metadata',key='PREVIEW_TIME',value='12:52:17')
    u=add(root,'UserConfigurations');flavors=options(u)
    scene=add(root,'Scene',backgroundColor='#000000')
    # A separate ambient tree has no fractional or second data dependencies.
    active=group(scene,'Active',alpha=255);variant(active,'alpha','0')
    rotor_layout(active,True,False);rotor_layout(active,False,False)
    hour(active,False);gate(active,False);transfer_dot(active)
    ambient=group(scene,'Ambient',alpha=0);variant(ambient,'alpha','255')
    only(ambient,ne('ambient_layout','time'),lambda p:(rotor_layout(p,True,True),rotor_layout(p,False,True)))
    hour(ambient,True);gate(ambient,True)
    field_group=group(scene,'LiveFields')
    variant(field_group,'alpha',select(eq('ambient_fields','on'),255,0))
    fields(field_group,False)
    slots(scene)
    write_xml(ROOT/'res/raw/watchface.xml',root)
    strings=E.Element('resources')
    for key,label in STRINGS.items():add(strings,'string',name=key).text=label
    write_xml(ROOT/'res/values/strings.xml',strings)
    # Metadata and contact points are generated from the actual controls.
    (ROOT/'source/editor-metadata.json').write_text(json.dumps({'id':'axial','name':'Axial','settings':SETTINGS,'complication_slots':SLOTS,'flavors':flavors},indent=2)+'\n')
if __name__=='__main__':main()
