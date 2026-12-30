#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile the original Overtone art model into bounded WFF 3/4 scene."""
import argparse,json,math,xml.etree.ElementTree as E
from pathlib import Path
import sys as _wff_sys
_wff_sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from normalize_wff import normalize_tree
ROOT=Path(__file__).resolve().parents[1]
def n(v):
    v=0 if abs(v)<1e-10 else v
    return f'{v:.9f}'.rstrip('0').rstrip('.') or '0'
def el(parent,tag,**kw): return E.SubElement(parent,tag,{k:str(v) for k,v in kw.items()})
def tr(parent,target,value):return el(parent,'Transform',target=target,value=value)
def variant(parent,alpha):return el(parent,'Variant',mode='AMBIENT',target='alpha',value=alpha,duration='0.4',interpolation='EASE_IN_OUT')
def group(parent,name,alpha=None):
    return el(parent,'Group',name=name,x=0,y=0,width=480,height=480,**({'alpha':alpha} if alpha is not None else {}))
def cond(parent,expressions):
    c=el(parent,'Condition');ex=el(c,'Expressions')
    for key,value in expressions.items():el(ex,'Expression',name=key).text=value
    return c
def compare(c,key):return el(c,'Compare',expression=key)
def image(parent,resource,xywh,alpha=None,**kw):
    p=el(parent,'PartImage',**dict(zip(('x','y','width','height'),xywh)),**kw)
    el(p,'Image',resource=resource)
    if alpha is not None:tr(p,'alpha',alpha)
    return p
B='[BATTERY_PERCENT]'
X=f'(345+28*sin(rad(1.8*{B})))'
Y=f'(338-1.99*{B})'
SEC='[SECOND_MILLISECOND]'
VALID=f'{B} >= 0 && {B} <= 100'
PALETTES=['violet','azure','crimson']
def alpha(v):return f'floor(clamp({v},0,1)*255+0.5)'
def active(parent,theme,m):
    bins=m['batteryBins'];phases=m['phases'];guard=m['guard'];side=m['side'];bsize=100/(bins-1);pstep=60/phases
    ranges={f'b{i}':f'{B} >= {n(i*bsize)} && {B} '+('<=' if i==bins-2 else '<')+f' {n((i+1)*bsize)}' for i in range(bins-1)}
    cb=cond(parent,ranges)
    for i in range(bins-1):
        battery=compare(cb,'b'+str(i))
        bf=f'clamp(({B}-{n(i*bsize)})/{n(bsize)},0,1)'
        # For integral phase boundaries, integer seconds select exactly
        # the same two poses. Only opacity and live geometry need fractional time.
        phase_clock='[SECOND]' if pstep.is_integer() else SEC
        cp=cond(battery,{f'p{j}':f'{phase_clock} >= {n(j*pstep)} && {phase_clock} < {n((j+1)*pstep)}' for j in range(phases)})
        for j in range(phases):
            phase=compare(cp,'p'+str(j))
            pf=f'clamp(({SEC}-{n(j*pstep)})/{n(pstep)},0,1)'
            # The four opaque images are composited in order, recovering bilinear weights
            # (1-b)(1-p), (1-b)p, b(1-p), bp. Translating each sample's knot to the actual
            # charge anchor avoids a ghost double-knot while interpolating charge.
            layers=((i,j,None),(i,(j+1)%phases,pf),(i+1,j,f'({bf})*(1-({pf}))/clamp(1-({bf})*({pf}),0.0001,1)'),
                    (i+1,(j+1)%phases,f'({bf})*({pf})'))
            for b,p,opacity in layers:
                actual=b/(bins-1);sx=345+28*math.sin(math.pi*actual);sy=338-199*actual
                # The raster is exactly pix×pix; its source bitmap is not a logical
                # 528×528 bitmap. Scale the parent scene group (top-left pivot) rather
                # than asking the renderer to allocate a display-sized PartImage per
                # atlas resource. This preserves the same authored image geometry and
                # lets both the newer and Watch Face Push memory evaluators agree.
                pix=m['pix']
                raster=el(phase,'Group',name=f'Pose raster {theme}-{i}-{j}-{b}-{p}',
                    x=-guard,y=-guard,width=pix,height=pix,pivotX=0,pivotY=0,
                    scaleX=n(side/pix),scaleY=n(side/pix))
                tr(raster,'x',f'{X}-{n(sx+guard)}')
                tr(raster,'y',f'{Y}-{n(sy+guard)}')
                image(raster,f'wave_{theme}_{b:02d}_{p:02d}',(0,0,pix,pix),
                    alpha=None if opacity is None else alpha(opacity),pivotX=0,pivotY=0)
def fit(v0,v1,v2):
    cy=(v2-v0)/(-199)
    cx=(v1-v0+99.5*cy)/28
    c=v0-345*cx-338*cy
    return c,cx,cy
def expression(coeff):
    c,x,y=coeff
    parts=[n(c)]
    for k,expr in [(x,X),(y,Y)]:
        if abs(k)>1e-9:parts += [('+' if k>=0 else '-')+n(abs(k))+'*'+expr]
    return ''.join(parts)
def cubic_points(path):
    start=path[0]
    for row in path[1:]:
        yield start,row[:2],row[2:4],row[4:6]
        start=row[4:6]
def bezier(points,t):
    u=1-t; weights=[u*u*u,3*u*u*t,3*u*t*t,t*t*t]
    return [sum(weights[j]*points[j][d] for j in range(4)) for d in range(2)]
def argb(rgb,a):return '#'+format(max(0,min(255,round(a*255))),'02X')+rgb.lstrip('#')[:6].upper()
def aod(parent,theme,m):
    p=m['palettes'][theme]
    # 18 segments per original cubic. Fit source's affine control coordinates against the
    # two real battery anchor axes; verification checks every integral charge point.
    for k in range(3):
        d=el(parent,'PartDraw',name=f'Ambient ribbon {theme} {k}',x=0,y=0,width=480,height=480,blendMode='SCREEN')
        paths=[row[k]['points'] for row in m['geometry']]
        curves=[list(cubic_points(p)) for p in paths]
        strength=m['geometry'][0][k]['alpha'];width=m['geometry'][0][k]['width']
        for ci in range(len(curves[0])):
            for j in range(18):
                points=[]
                for step in (j,j+1):
                    samples=[bezier(curves[l][ci],step/18) for l in range(3)]
                    points.extend(expression(fit(*[s[dim] for s in samples])) for dim in range(2))
                line=el(d,'Line',startX=0,startY=0,endX=0,endY=0)
                st=el(line,'Stroke',color='#FFFFFFFF',thickness=n(width),cap='ROUND')
                if k==0 or k==1:
                    col,light=(p[2],p[3]) if k==0 else (p[3],p[4])
                    colors=[argb(col,strength*118/255),argb(col,strength),argb(light,strength),argb(col,strength*171/255),argb(col,0)]
                    el(st,'LinearGradient',startX=0,startY=419,endX=0,endY=0,colors=' '.join(colors),positions='0 0.26 0.56 0.8 1')
                else:
                    colors=[argb('#fff8cf',strength),argb(p[5],strength),argb(p[2],strength*50/255),argb(p[2],0)]
                    grad=el(st,'RadialGradient',centerX=345,centerY=338,radius=121,colors=' '.join(colors),positions='0 0.37 0.65 1')
                    tr(grad,'centerX',X);tr(grad,'centerY',Y)
                for target,value in zip(('startX','startY','endX','endY'),points):tr(line,target,value)
def active_core(parent,theme,m):
    # Exact original thread(4,0), animated continuously via the current local second phase.
    # Piecewise cubic Bézier sampled into native dynamic Line primitives. Unlike the diffuse
    # source atlas, the bright loop does not crossfade between pose samples.
    a=f'sin(rad(6*{SEC}))';b=f'cos(rad(6*{SEC}))';d=f'sin(rad(12*{SEC}+51.566201561774))'
    x=X;y=Y
    # Coordinate vector in the affine basis [constant, X, Y, sin(phi), cos(phi), sin(2phi+.9)].
    def v(c=0,x=0,y=0,a=0,b=0,d=0):return (c,x,y,a,b,d)
    curves=[
        [(v(88),v(481)),(v(327),v(340.3,y=.35)),(v(-23,x=1),v(60,y=1,b=13)),(v(x=1),v(y=1))],
        [(v(x=1),v(y=1)),(v(41,x=1,a=6),v(-74,y=1,b=6)),(v(40,x=1),v(-19,y=1)),(v(-4,x=1),v(8,y=1))],
        [(v(-4,x=1),v(8,y=1)),(v(-46,x=1),v(39,y=1)),(v(-46,x=1,d=10),v(98,y=1)),(v(271),v(507))]
    ]
    def coeff(points,t,dim):
        u=1-t;w=[u*u*u,3*u*u*t,3*u*t*t,t*t*t]
        vals=[sum(w[i]*points[i][dim][k] for i in range(4)) for k in range(6)]
        text=n(vals[0])
        for value,basis in zip(vals[1:],(x,y,a,b,d)):
            if abs(value)>1e-9:text+=('+' if value>=0 else '-')+n(abs(value))+'*('+basis+')'
        return text
    layer=el(parent,'PartDraw',name=f'Live bright knot {theme}',x=0,y=0,width=480,height=480,blendMode='SCREEN')
    pal=m['palettes'][theme]
    colors=[argb('#fff8cf',.71),argb(pal[5],.71),argb(pal[2],.71*50/255),argb(pal[2],0)]
    for curve in curves:
        for j in range(12):
            line=el(layer,'Line',startX=0,startY=0,endX=0,endY=0)
            st=el(line,'Stroke',color='#FFFFFFFF',thickness='1.15',cap='ROUND')
            grad=el(st,'RadialGradient',centerX=345,centerY=338,radius=121,colors=' '.join(colors),positions='0 0.37 0.65 1')
            tr(grad,'centerX',X);tr(grad,'centerY',Y)
            for target,t,dim in [('startX',j/12,0),('startY',j/12,1),('endX',(j+1)/12,0),('endY',(j+1)/12,1)]:
                tr(line,target,coeff(curve,t,dim))
def digits(parent,theme,ambient):
    for i in range(4):
        row=i//2;x=90+(i%2)*94;y=82+120*row
        source='[HOUR_0_23]' if row==0 else '[MINUTE]'
        expr=f'floor({source}/10)' if i%2==0 else f'({source}%10)'
        c=cond(parent,{f'd{j}':f'{expr} == {j}' for j in range(10)})
        for j in range(10):
            image(compare(c,f'd{j}'),f'digit_{"aod" if ambient else theme}_{row}_{j}',(x,y,94,112),pivotX=0,pivotY=0)
def choose(idx,values):
    return '('+''.join(f'({idx})=={i}?{n(v)}:' for i,v in enumerate(values[:-1]))+n(values[-1])+')'
def date(parent,theme,ambient,m):
    types=['weekday','day','month'];idx=['[DAY_OF_WEEK]-1','[DAY]-1','[MONTH]-1']
    token=m['tokens'];adv=[choose(e,[r['advance'] for r in token[t]]) for e,t in zip(idx,types)]
    total=f'({adv[0]}+{adv[1]}+{adv[2]}+{n(2*m["space"]-m["track"])})'
    q=f'clamp(164/{total},0,1)'
    left=f'(179-({total})*({q})/2)'
    offsets=[left,f'{left}+({adv[0]}+{n(m["space"])})*({q})',f'{left}+({adv[0]}+{adv[1]}+{n(2*m["space"])})*({q})']
    color='#A69BAD' if ambient else m['palettes'][theme][6].upper()
    for i,t in enumerate(types):
        g=el(parent,'Group',name='Date '+t,x=0,y=329,width=max(v['width'] for v in token[t]),height=22,pivotX=0,pivotY='0.818181818',tintColor=color)
        tr(g,'x',offsets[i]);tr(g,'y','329.5');tr(g,'scaleX',q);tr(g,'scaleY',q)
        c=cond(g,{f'd{j}':f'({idx[i]})=={j}' for j in range(len(token[t]))})
        for j,item in enumerate(token[t]):
            image(compare(c,f'd{j}'),f'date_{t}_{j}',(0,0,item['width'],22),pivotX=0,pivotY=0)
def xml(m,out):
    root=E.Element('WatchFace',{'width':'480','height':'480'})
    el(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL');el(root,'Metadata',key='PREVIEW_TIME',value='10:35:00')
    uc=el(root,'UserConfigurations');lc=el(uc,'ListConfiguration',id='palette',displayName='palette',defaultValue='violet')
    for p in PALETTES:el(lc,'ListOption',id=p,displayName=p)
    scene=el(root,'Scene',backgroundColor='#000000')
    # Separate active and ambient branches: the high-memory wave bank is not used in AOD.
    g=group(scene,'Active',255);variant(g,0)
    pc=cond(g,{p:f'[CONFIGURATION.palette] == "{p}"' for p in PALETTES})
    for t,p in enumerate(PALETTES):
        mode=compare(pc,p)
        v=cond(mode,{'valid':VALID,'invalid':f'!({VALID})'})
        valid=compare(v,'valid');active(valid,t,m);active_core(valid,t,m)
        # No fake battery cue when platform data is unavailable.
        fallback=compare(v,'invalid');bg=el(fallback,'PartDraw',x=0,y=0,width=480,height=480)
        rect=el(bg,'Rectangle',x=0,y=0,width=480,height=480);el(rect,'Fill',color=m['palettes'][t][0])
        digits(mode,t,False);date(mode,t,False,m)
    g=group(scene,'Ambient',0);variant(g,255)
    pc=cond(g,{p:f'[CONFIGURATION.palette] == "{p}"' for p in PALETTES})
    for t,p in enumerate(PALETTES):
        mode=compare(pc,p);v=cond(mode,{'valid':VALID});aod(compare(v,'valid'),t,m)
    digits(g,0,True);date(g,0,True,m)
    slot=el(scene,'ComplicationSlot',slotId=1,displayName='provider',x=138,y=28,width=82,height=26,supportedTypes='SHORT_TEXT MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
    el(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
    el(slot,'BoundingRoundBox',x=0,y=0,width=82,height=26,cornerRadius=13)
    el(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
    short=el(slot,'Complication',type='SHORT_TEXT')
    pt=el(short,'PartText',x=0,y=0,width=82,height=26)
    txt=el(pt,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
    ft=el(txt,'Font',family='SYNC_TO_DEVICE',size=15,color='#F5EAFF')
    templ=el(ft,'Template');templ.text='%s';el(templ,'Parameter',expression='[COMPLICATION.TEXT]')
    icon=el(slot,'Complication',type='MONOCHROMATIC_IMAGE')
    image(icon,'[COMPLICATION.MONOCHROMATIC_IMAGE]',(29,1,24,24),tintColor='#F5EAFF')
    el(slot,'Complication',type='EMPTY')
    normalize_tree(root);E.indent(root);E.ElementTree(root).write(out,encoding='UTF-8',xml_declaration=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',type=Path,required=True);p.add_argument('--xml',type=Path,default=ROOT/'res/raw/watchface.xml');a=p.parse_args()
    xml(json.loads(a.model.read_text()),a.xml)
