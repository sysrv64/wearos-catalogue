"""GPL-3.0-or-later. Declarative WFF compilation of the native Lustre layers."""
import json,xml.etree.ElementTree as E
from pathlib import Path
P=Path(__file__).resolve().parents[1]
B=json.loads((P/'source/bounds.json').read_text())
def el(p,tag,**kw):return E.SubElement(p,tag,{a:str(b) for a,b in kw.items()})
def group(p,name,alpha=255):return el(p,'Group',name=name,x=0,y=0,width=480,height=480,alpha=alpha)
def pic(p,name,box=(0,0,480,480)):
    x,y,x1,y1=box
    part=el(p,'PartImage',x=x,y=y,width=x1-x,height=y1-y)
    el(part,'Image',resource=name);return part
def tx(p,target,value):return el(p,'Transform',target=target,value=value)
def mode(parent,ambient):
    m='ambient' if ambient else 'active'
    g=group(parent,m+'Dial',0 if ambient else 255)
    el(g,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
    return g
def condition(parent):
    c=el(parent,'Condition');expr=el(c,'Expressions')
    for p,id in enumerate(('bloom','lagoon','ember')):
        el(expr,'Expression',name=f'p{p}').text=f'[CONFIGURATION.palette] == "{id}"'
    return c
def smooth(s):
    d=f'clamp({s},0,1)'
    return f'({d}*{d}*(3-2*{d}))'
def opening(cut,i):
    # Periodic angular difference around midnight/minute 00. Expression is continuous at wraps.
    d=f'((({cut})-{i}+18)%12-6)'
    return f'255*{smooth(f"({d}+.09)/.18")}*(1-{smooth(f"({d}-.91)/.18")})'
def hands(parent,m,ambient):
    sec='0' if ambient else '[SECOND_MILLISECOND]'
    for n,a in [('hour',f'[HOUR_0_11]*30+[MINUTE]*.5+({sec})/120'),('minute',f'[MINUTE]*6+({sec})/10')]:
        g=group(parent,m+n.title());tx(g,'angle',a);pic(g,m+'_'+n)
def complication(scene):
    slot=el(scene,'ComplicationSlot',x=190,y=352,width=100,height=44,slotId=101,name='data_bottom',displayName='data_bottom',isCustomizable='TRUE',supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE GOAL_PROGRESS EMPTY')
    el(slot,'BoundingRoundBox',x=0,y=0,width=100,height=44,cornerRadius=22)
    el(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
    el(slot,'Complication',type='EMPTY')
    for typ in ('SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','GOAL_PROGRESS'):
        c=el(slot,'Complication',type=typ)
        for ambient in (False,True):
            g=el(c,'Group',name='data_'+typ+('_ambient' if ambient else '_active'),x=0,y=0,width=100,height=44,alpha=0 if ambient else 255)
            el(g,'Variant',mode='AMBIENT',target='alpha',value=255 if ambient else 0)
            bg=el(g,'PartDraw',x=0,y=0,width=100,height=44)
            rr=el(bg,'RoundRectangle',x=2,y=2,width=96,height=40,cornerRadiusX=20,cornerRadiusY=20)
            el(rr,'Fill',color='#000000' if ambient else '#CD20152B')
            rr=el(bg,'RoundRectangle',x=2,y=2,width=96,height=40,cornerRadiusX=20,cornerRadiusY=20)
            el(rr,'Stroke',color='#67495E' if ambient else '#AB94AA',thickness=1)
            if typ=='MONOCHROMATIC_IMAGE':
                part=el(g,'PartImage',x=32,y=4,width=36,height=36,tintColor='#FFFFFF')
                el(part,'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
            else:
                part=el(g,'PartText',x=5,y=1,width=90,height=42)
                t=el(part,'Text',align='CENTER',maxLines=1,isAutoSize='TRUE',ellipsis='TRUE')
                font=el(t,'Font',family='SYNC_TO_DEVICE',size=18,weight='BOLD',color='#CCCCCC' if ambient else '#FFFFFF')
                template=el(font,'Template');template.text='%s'
                expr='[COMPLICATION.TEXT]' if typ=='SHORT_TEXT' else f'[COMPLICATION.TEXT] != null && [COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.#", [COMPLICATION.{typ}_VALUE])'
                el(template,'Parameter',expression=expr)
def compile():
    root=E.Element('WatchFace',width='480',height='480')
    el(root,'Metadata',key='CLOCK_TYPE',value='ANALOG')
    el(root,'Metadata',key='PREVIEW_TIME',value='19:36:10')
    u=el(root,'UserConfigurations')
    for id,label,default,options in [('palette','palette','bloom',('bloom','lagoon','ember')),('needle','needle','on',('on','off'))]:
        c=el(u,'ListConfiguration',id=id,displayName=label,defaultValue=default)
        for op in options:el(c,'ListOption',id=op,displayName=id+'_'+op)
    scene=el(root,'Scene',backgroundColor='#000000')
    for ambient in (False,True):
        m='ambient' if ambient else 'active';g=mode(scene,ambient)
        # Target the next integral second. On consecutive updates, the
        # native interpolation spans the current and next analytic samples.
        # The minute fan is decorative; active/ambient hands remain exact.
        s='0' if ambient else '[SECOND]+1'
        cut=f'([MINUTE]+({s})/60)/5'
        c=condition(g)
        for p in range(3):
            branch=el(c,'Compare',expression=f'p{p}')
            branch=group(branch,f'{m}Palette{p}')
            pic(branch,f'{m}_{p}')
            for i in range(12):
                name=f'{m}_{p}_fan_{i}'
                # If a device begins interpolation from the declared
                # base on first wake, inactive fans must not flash white.
                fan=group(branch,f'{m}Fan{p}_{i}',0 if not ambient else 255)
                opacity=tx(fan,'alpha',opening(cut,i))
                if not ambient:
                    el(opacity,'Animation',duration=1,fps=15,interpolation='LINEAR')
                pic(fan,name,B[name])
        if not ambient:
            reflection=group(g,'activeReflection');tx(reflection,'angle','[SECOND_MILLISECOND]*6')
            for n in ('reflection_shadow','reflection_glint'):pic(reflection,n)
        hands(g,m,ambient)
        if not ambient:
            needle=group(g,'activeSeconds');tx(needle,'alpha','[CONFIGURATION.needle] == "on" ? 255 : 0')
            tx(needle,'angle','[SECOND_MILLISECOND]*6')
            c=condition(needle)
            for p in range(3):pic(el(c,'Compare',expression=f'p{p}'),f'seconds_{p}')
        c=condition(g)
        for p in range(3):
            name=f'{m}_pin_{p}';pic(el(c,'Compare',expression=f'p{p}'),name,B[name])
    complication(scene)
    E.indent(root);E.ElementTree(root).write(P/'res/raw/watchface.xml',encoding='utf-8',xml_declaration=True)
if __name__=='__main__':compile()
