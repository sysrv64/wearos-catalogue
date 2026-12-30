#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compile the original Poise vector area model into resource-only WFF4."""
import argparse,json,xml.etree.ElementTree as E
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MASTER=json.loads((ROOT/'concept/digits.json').read_text())
WIDTH=[1,.61,.955,.98,1.036,.945,.985,.935,1,.985]
WG,HG,PAD=112,200,5
WW,HH=WG+2*PAD,HG+2*PAD
def fmt(v):return str(v) if isinstance(v,(str,int)) else f'{v:.12f}'.rstrip('0').rstrip('.')
def node(p,t,**a):return E.SubElement(p,t,{k:fmt(v) for k,v in a.items()})
def box(p,t='Group',name=None,x=0,y=0,width=480,height=480,**kw):
    if name is not None:kw['name']=name
    return node(p,t,x=x,y=y,width=width,height=height,**kw)
def xf(p,t,v):node(p,'Transform',target=t,value=v)
def r(n):return f'[REFERENCE.{n}]'
def config(n):return f'[CONFIGURATION.{n}]'
def ref(p,n,expr,default=0):
    q=box(p,'PartDraw',n,width=1,height=1)
    ln=node(q,'Line',startX=0,startY=0,endX=0,endY=0)
    node(ln,'Stroke',color='#00000000',thickness=1,cap='BUTT')
    xf(ln,'startX',expr)
    node(ln,'Reference',name=n,source='startX',defaultValue=default)
    return r(n)
def ink(d,i):
    k=min(14,int(i));u=i-k;m=MASTER[d]['m'];a=m[k]['area'];b=m[k+1]['area']
    return (1-u)*a+u*b+4*u*(1-u)*(m[k]['mid']-(a+b)*.5)
def table(expr,values,base=0):
    # Binary search tree rather than a linear list of digit comparisons.
    if len(values)==1:return fmt(values[0])
    mid=len(values)//2
    return f'({expr} < {base+mid} ? {table(expr,values[:mid],base)} : {table(expr,values[mid:],base+mid)})'
def sumink(ds,i):
    a=[WIDTH[d]*ink(d,i) for d in range(10)]
    return f'{table(ds[0],a)}+{table(ds[1],a)}'
def color(i):return config(f'palette.{i}')
def cond(p,expressions):
    c=node(p,'Condition'); es=node(c,'Expressions')
    for n,v in expressions:node(es,'Expression',name=n).text=v
    return c
def compare(c,n):return node(c,'Compare',expression=n)
def image(p,n,col,x=0,y=0,w=WW,h=HH,**a):
    q=box(p,'PartImage',x=x,y=y,width=w,height=h,tintColor=col,**a)
    node(q,'Image',resource=n)
    return q
def glyph_code(kind,k,d):
    base={'f':0xe000,'e':0xe200,'a':0xe400,'b':0xe500}[kind]
    first=9 if kind=='a' else 8
    last=22 if kind=='a' else 56
    chars=''.join(chr(base+(i-first)*10+j) for i in range(first,last+1) for j in range(10))
    offset=f'(({k})-{first})*10+({d})'
    return f'subText("{chars}",{offset},{offset}+1)'
def glyph_text(p,name,kind,k,d,col,expr=None):
    q=box(p,'PartText',name=name,width=WW,height=HH)
    t=node(q,'Text',align='START',maxLines=1,ellipsis='FALSE')
    f=node(t,'Font',family='poise_drawn',size=210,color=col)
    if expr:xf(f,'color',expr)
    tp=node(f,'Template');tp.text='%s'
    node(tp,'Parameter',expression=glyph_code(kind,k,d))
    return q
def render_digit(row,ident,d,k,sx,sy,x,y,top,ambient,echo,first,last):
    g=box(row,name=ident,width=WW,height=HH,pivotX=0,pivotY=0)
    xf(g,'x',f'{x}-{PAD}*{sx}')
    xf(g,'y',f'{y}-{PAD}*{sy}')
    xf(g,'scaleX',sx);xf(g,'scaleY',sy)
    def layers(container,col,suffix):
        n=ident+suffix
        if ambient:
            glyph_text(container,n+'Ambient','a',k,d,col);return
        # Gate Echo2/Echo1/FrontStroke so inactive half of minute skips 12 PartText layouts.
        ec=cond(container,[('echo_on',f'{echo} > 0')])
        ec_g=box(compare(ec,'echo_on'),name=n+'EchoWrap',width=WW,height=HH)
        for j in (2,1):
            h=box(ec_g,name=n+f'Echo{j}',width=WW,height=HH,alpha=0)
            xf(h,'x',f'{-8*j if top else 8*j}*{echo}/{sx}')
            xf(h,'alpha',f'255*clamp(2*{echo},0,1)')
            glyph_text(h,n+f'EchoFill{j}','f',k,d,'#000000')
            glyph_text(h,n+f'EchoLine{j}','e',k,d,col)
        front=glyph_text(ec_g,n+'FrontStroke','b',k,d,'#000000')
        xf(front,'alpha',f'255*clamp(2*{echo},0,1)')
        glyph_text(container,n+'Fill','f',k,d,col)
    role=3 if ambient else 0
    if top:
        c=cond(g,[('accent',f'{d} == 1')])
        accent=box(compare(c,'accent'),name=ident+'Accent',width=WW,height=HH)
        normal=box(node(c,'Default'),name=ident+'Normal',width=WW,height=HH)
        layers(accent,color(4 if ambient else 1),'Accent')
        layers(normal,color(role),'Normal')
    else:
        layers(g,color(role),'')
def choose_step(target,areas,lo=0,*,return_area=False):
    # The index and its selected area share exactly the same decision boundaries.
    # Returning the area directly avoids expanding the whole index-selection
    # tree at every comparison in a second lookup indexed by that result.
    if len(areas)==1:return areas[0] if return_area else str(lo)
    mid=len(areas)//2
    left=choose_step(target,areas[:mid],lo,return_area=return_area)
    right=choose_step(target,areas[mid:],lo+mid,return_area=return_area)
    return f'({target} <= ({areas[mid-1]}+{areas[mid]})/2 ? {left} : {right})'
def row_math(parent,prefix,ds,base,cap,phase,top,ambient):
    f=ref(parent,prefix+'f',phase,.5)
    h=ref(parent,prefix+'h',f'111+98*{f}',160)
    gap=ref(parent,prefix+'gap',f'12+{f}+14*clamp(2*{f}-1,0,1)',12.5)
    w=ref(parent,prefix+'unit',f'92+25*{f}',104.5)
    target=ref(parent,prefix+'target',f'{base}+{cap}*{f}',10000)
    norm=ref(parent,prefix+'norm',f'{target}/({h}*{w})',.5)
    first,last,step=(9,22,2) if ambient else (8,56,4)
    areas=[ref(parent,f'{prefix}ink{a}',sumink(ds,a/step),.5) for a in range(first,last+1)]
    k=ref(parent,prefix+'k',choose_step(norm,areas,first),first)
    qa=ref(parent,prefix+'quant',choose_step(norm,areas,first,return_area=True),.5)
    # correction remains a public semantic-contract reference.
    ref(parent,prefix+'correction',f'{norm}/{qa}',1)
    corrected_width=ref(parent,prefix+'correctedWidth',f'{target}/({h}*{qa})',100)
    xwidth=[ref(parent,prefix+f'width{i}',f'{corrected_width}*{table(d,WIDTH)}',100) for i,d in enumerate(ds)]
    total=ref(parent,prefix+'total',f'{xwidth[0]}+{xwidth[1]}+{gap}',210)
    x=ref(parent,prefix+'x',f'{111.22 if top else 368.78}-{total}*{0.03 if top else 0.97}',120)
    y=ref(parent,prefix+'y','59' if top else f'421-{h}',59 if top else 261)
    sx=[ref(parent,prefix+f'sx{i}',f'{a}/{WG}',1) for i,a in enumerate(xwidth)]
    sy=ref(parent,prefix+'sy',f'{h}/{HG}',1)
    x2=ref(parent,prefix+'x2',f'{x}+{xwidth[0]}+{gap}',240)
    echo=ref(parent,prefix+'echo',f'clamp(({h}-160)/49,0,1)',0)
    return dict(prefix=prefix,ds=ds,k=k,sx=sx,sy=sy,x=[x,x2],y=y,top=top,ambient=ambient,echo=echo,first=first,last=last)
def draw_row(parent,info):
    row=box(parent,name=info['prefix']+'Row')
    for j,d in enumerate(info['ds']):
        render_digit(row,info['prefix']+f'Digit{j}',d,info['k'],info['sx'][j],info['sy'],info['x'][j],info['y'],info['top'],info['ambient'],info['echo'],info['first'],info['last'])
def clock_group(scene,ambient,shared):
    title='a' if ambient else 'l'
    # Each mode owns its calculation bank; AOD never evaluates seconds-driven geometry.
    math=box(scene,name='AmbientMath' if ambient else 'LiveMath',alpha=0 if ambient else 255)
    node(math,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
    if not ambient:
        sec=ref(math,'sec','[SECOND]+[MILLISECOND]/1000',5.35)
        spring=ref(math,'spring',f'clamp({sec}/.55,0,1)',1)
        phase=ref(math,'phase',f'{config("motion")} == "balanced" ? .5 : ({sec}<.55 ? 1+({sec}/60-1)*{spring}*{spring}*(3-2*{spring}):{sec}/60)',.5)
    else:phase='.5'
    a=row_math(math,title+'h',shared[0],shared[2],shared[4],f'1-({phase})',True,ambient)
    b=row_math(math,title+'m',shared[1],shared[3],shared[4],phase,False,ambient)
    if not ambient:
        divx=ref(math,'dividerX',f'131+218*{phase}',240)
        divy=ref(math,'dividerY',f'59+{r("lhh")}+21',240)
        d0=ref(math,'sec0','floor([SECOND]/10)',0);d1=ref(math,'sec1','[SECOND]%10',5)
        w0=ref(math,'secw0',f'{d0}==1?10:16',16);w1=ref(math,'secw1',f'{d1}==1?10:16',16)
        x0=ref(math,'secx0',f'{divx}-({w0}+{w1}+3)/2',222.5)
        x1=ref(math,'secx1',f'{x0}+{w0}+3',241.5)
    g=box(scene,name='Ambient' if ambient else 'Active',alpha=0 if ambient else 255)
    node(g,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
    draw_row(g,a);draw_row(g,b)
    if not ambient:
        d=box(g,name='Divider',alpha=255)
        xf(d,'alpha',f'{config("motion")} == "balanced" ? 0 : 255')
        part=box(d,'PartDraw',name='Rule')
        for start,end,col,l in ((103,106,color(1),True),(156,377,color(2),False)):
            ln=node(part,'Line',startX=start,startY=240,endX=end,endY=240)
            node(ln,'Stroke',color=col,thickness=2,cap='BUTT')
            for field,v in [('startY',divy),('endY',divy),('endX' if l else 'startX',f'{divx}{"-25" if l else "+25"}')]:xf(ln,field,v)
        for j,(dig,w,xx) in enumerate(((d0,w0,x0),(d1,w1,x1))):
            gg=box(d,name=f'SecondDigit{j}',width=WW,height=HH,pivotX=0,pivotY=0)
            xf(gg,'x',f'{xx}-{PAD}*{w}/{WG}')
            xf(gg,'y',f'{divy}-11-{PAD}*22/{HG}')
            xf(gg,'scaleX',f'{w}/{WG}');xf(gg,'scaleY',f'22/{HG}')
            glyph_text(gg,f'SecondsGlyph{j}','f','40',dig,color(1))
def optional_provider(scene, slot_id, label, y):
    slot=node(scene,'ComplicationSlot',slotId=slot_id,displayName=label,x=192,y=y,width=96,height=30,
      supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
    node(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
    node(slot,'BoundingRoundBox',x=0,y=0,width=96,height=30,cornerRadius=15)
    node(slot,'Variant',mode='AMBIENT',target='alpha',value=0)
    for typ,expr in [('SHORT_TEXT','[COMPLICATION.TEXT]'),('RANGED_VALUE','textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')]:
        c=node(slot,'Complication',type=typ)
        q=box(c,'PartText',name=f'Provider{slot_id}{typ}',width=96,height=30)
        t=node(q,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE')
        f=node(t,'Font',family='SYNC_TO_DEVICE',size=15,color=color(0))
        tp=node(f,'Template');tp.text='%s';node(tp,'Parameter',expression=expr)
    c=node(slot,'Complication',type='MONOCHROMATIC_IMAGE')
    image(c,'[COMPLICATION.MONOCHROMATIC_IMAGE]',color(0),36,3,24,24)
    node(slot,'Complication',type='EMPTY')
def generate():
    root=E.Element('WatchFace',width='480',height='480',clipShape='CIRCLE')
    node(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL')
    node(root,'Metadata',key='PREVIEW_TIME',value='10:48:05')
    cfg=node(root,'UserConfigurations')
    pal=node(cfg,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
    pals={'original':'#F6F7F9 #FF1931 #606266 #BABEC2 #DF2638',
          'frost':'#F6F7F9 #52C9EF #52666E #B9C9CE #48B0CF',
          'amber':'#FEF8ED #FF9A37 #74624D #C7BDAA #E18D36',
          'mono':'#F3F4F4 #B6BABC #5D6162 #B9BDBE #A8ABAC'}
    pals.update({
        'orchid': '#FAF1FF #D4A4FF #74657E #C9B9D1 #AE79D8',
        'jade': '#F0FFF8 #61DFB7 #526B61 #B6D0C5 #3EAD8B',
        'coral': '#FFF2EC #FF916F #775F58 #D4BDB4 #D4644B',
    })
    for k,v in pals.items():node(pal,'ColorOption',id=k,displayName=k,colors=v)
    mot=node(cfg,'ListConfiguration',id='motion',displayName='motion',defaultValue='transfer')
    for k in ('transfer','balanced'):node(mot,'ListOption',id=k,displayName=k)
    scene=node(root,'Scene',backgroundColor='#000000')
    sh=box(scene,name='SharedMath')
    hh=[ref(sh,'h0','floor([HOUR_0_23]/10)',1),ref(sh,'h1','[HOUR_0_23]%10',0)]
    mm=[ref(sh,'m0','floor([MINUTE]/10)',4),ref(sh,'m1','[MINUTE]%10',8)]
    bH=ref(sh,'baseHour',f'111*92*({sumink(hh,2)})',10000)
    bM=ref(sh,'baseMinute',f'111*92*({sumink(mm,2)})',10000)
    cH=ref(sh,'capHour',f'209*117*({sumink(hh,14)})-{bH}',20000)
    cM=ref(sh,'capMinute',f'209*117*({sumink(mm,14)})-{bM}',20000)
    cap=ref(sh,'power',f'{cH}<{cM}?{cH}:{cM}',20000)
    clock_group(scene,False,(hh,mm,bH,bM,cap))
    clock_group(scene,True,(hh,mm,bH,bM,cap))
    # The bottom row is anchored at y=421. Maximum authored stroke is
    # 6px, so y=430 leaves a dedicated clear complication strip.
    optional_provider(scene, 1, 'provider', 20)
    optional_provider(scene, 2, 'provider_bottom', 430)
    E.indent(root,space='  ')
    return E.tostring(root,encoding='utf-8',xml_declaration=True)+b'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(generate())
