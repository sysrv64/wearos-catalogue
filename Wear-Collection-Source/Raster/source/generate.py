#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Native WFF scene: no embedded clock time or pre-rendered animation frames."""
from pathlib import Path
import xml.etree.ElementTree as ET
from render import PALETTES
ROOT=Path(__file__).resolve().parents[1]
def N(p,tag,**attrs):return ET.SubElement(p,tag,{k:str(v) for k,v in attrs.items()})
def group(p,name,**kw):return N(p,'Group',name=name,x=0,y=0,width=480,height=480,**kw)
def variant(p,alpha):N(p,'Variant',mode='AMBIENT',target='alpha',value=alpha)
def tr(p,target,value):N(p,'Transform',target=target,value=value)
def choices(parent,name,expression,values,asset,x,y,w,h):
    g=group(parent,name)
    cond=N(g,'Condition');ex=N(cond,'Expressions')
    for n in values:N(ex,'Expression',name=f'choice_{n}').text=f'({expression}) == {n}'
    for n in values:
        compare=N(cond,'Compare',expression=f'choice_{n}')
        p=N(compare,'PartImage',name=f'{name}_{n}',x=int(x),y=y,width=w,height=h)
        if x!=int(x):tr(p,'x',format(x,'.9f'))
        N(p,'Image',resource=asset(n))
    return g
def rows(parent,style):
    for label,y,expression,maximum in [('HourTens',67,'floor([HOUR_0_23]/10)',3),('HourOnes',67,'[HOUR_0_23]%10',10),
        ('MinuteTens',245,'floor([MINUTE]/10)',6),('MinuteOnes',245,'[MINUTE]%10',10)]:
        x=(104 if label.endswith('Tens') else 242) if style=='dot' else (105 if label.endswith('Tens') else 105+95*266/185)
        choices(parent,style.title()+label,expression,range(maximum),lambda i:f'ras_{style}_{i}',x,y,134,168)

def mask(parent,kind):
    cut='(69+342*[SECOND_MILLISECOND]/60)'
    draw=N(parent,'PartDraw',name=kind+'Clip',x=0,y=0,width=480,height=480,renderMode='MASK')
    r=N(draw,'Rectangle',x=0,y=0,width=480,height=480)
    if kind=='Solid':tr(r,'height',f'clamp({cut}-4,0,480)')
    else:
        tr(r,'y',f'{cut}+4');tr(r,'height',f'480-({cut}+4)')
    N(r,'Fill',color='#FFFFFF')
def bitmap_seconds(root):
    # Use an exact two-character Word, not separate glyphs. The original
    # proportional pair masks have subpixel-dependent centred letter spacing.
    fonts=N(root,'BitmapFonts')
    font=N(fonts,'BitmapFont',name='raster_seconds')
    for second in range(60):
        N(font,'Word',name=f'{second:02d}',resource=f'ras_seconds_{second}',width=46,height=30)

def seconds_word(parent):
    digits=''.join(f'{second:02d}' for second in range(60))
    pt=N(parent,'PartText',name='SecondWord',x=217,y=425,width=46,height=30)
    text=N(pt,'Text',align='CENTER',maxLines=1)
    font=N(text,'BitmapFont',family='raster_seconds',size=30,color='#FFFFFF')
    template=N(font,'Template')
    template.text='%s'
    # Explicit ASCII text avoids locale-dependent numerals or a stateful image cycle.
    N(template,'Parameter',expression=f'subText("{digits}",[SECOND]*2,[SECOND]*2+2)')

def gen():
    root=ET.Element('WatchFace',{'width':'480','height':'480'})
    N(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL');N(root,'Metadata',key='PREVIEW_TIME',value='19:27:12')
    bitmap_seconds(root)
    c=N(root,'UserConfigurations')
    palette=N(c,'ColorConfiguration',id='palette',displayName='palette',defaultValue='original')
    for k,v in PALETTES.items():N(palette,'ColorOption',id=k,displayName=k,colors=' '.join(v))
    scene=N(root,'Scene',backgroundColor='#000000')
    active=group(scene,'Active',alpha=255);variant(active,0)
    dots=group(active,'DotMatrix',tintColor='[CONFIGURATION.palette.0]');mask(dots,'Dot');rows(dots,'dot')
    solid=group(active,'SolidGlyphs',tintColor='[CONFIGURATION.palette.0]');mask(solid,'Solid');rows(solid,'solid')
    scan=group(active,'ScanLine',tintColor='[CONFIGURATION.palette.1]')
    cut='(69+342*[SECOND_MILLISECOND]/60)';chord=f'sqrt(217*217-({cut}-240)*({cut}-240))'
    part=N(scan,'PartDraw',name='ScannerStroke',x=0,y=0,width=480,height=480)
    line=N(part,'Line',startX=23,startY=240,endX=457,endY=240)
    tr(line,'startX',f'240-{chord}');tr(line,'endX',f'240+{chord}')
    tr(line,'startY',cut);tr(line,'endY',cut);N(line,'Stroke',color='#FFFFFF',thickness=4,cap='BUTT')
    for sign,nominal in [('-',17),('+',451)]:
        e=N(part,'Ellipse',x=nominal,y=234,width=12,height=12)
        tr(e,'x',f'240{sign}{chord}-6');tr(e,'y',f'{cut}-6');N(e,'Fill',color='#FFFFFF')
    sec=group(active,'Seconds',tintColor='[CONFIGURATION.palette.1]')
    seconds_word(group(sec,'SecondsDigits'))
    ambient=group(scene,'AmbientOutline',alpha=0,tintColor='[CONFIGURATION.palette.2]');variant(ambient,255);rows(ambient,'outline')
    # Retain the exact calendar design in both modes with a mode-specific tint.
    for mode,alpha,color in [('CalendarActive',255,0),('CalendarAmbient',0,3)]:
        g=group(scene,mode,alpha=alpha,tintColor=f'[CONFIGURATION.palette.{color}]');variant(g,255-alpha)
        choices(g,mode+'Weekday','[DAY_OF_WEEK]',range(1,8),lambda i:f'ras_weekday_{i}',185,29,110,26)
        choices(g,mode+'DateTens','floor([DAY]/10)',range(4),lambda i:f'ras_date_tens_{i}',185,29,110,26)
        choices(g,mode+'DateOnes','[DAY]%10',range(10),lambda i:f'ras_date_ones_{i}',185,29,110,26)
    # Four symmetric corner strips clear the calendar, digit rectangles and
    # the scan line's full travel. Empty defaults preserve the intended dial.
    def provider_slot(i,label,x,y):
        name = 'OptionalReading' if i == 1 else f'OptionalReading{i}'
        slot = N(scene,'ComplicationSlot',name=name,slotId=i,displayName=label,
                 x=x,y=y,width=60,height=20,
                 supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',
                 isCustomizable='TRUE')
        N(slot,'DefaultProviderPolicy',defaultSystemProvider='EMPTY',defaultSystemProviderType='EMPTY')
        N(slot,'BoundingRoundBox',x=0,y=0,width=60,height=20,cornerRadius=10)
        variant(slot,0)
        for kind,expression in [
            ('SHORT_TEXT','[COMPLICATION.TEXT]'),
            ('RANGED_VALUE','textLength([COMPLICATION.TEXT])>0 ? [COMPLICATION.TEXT] : numberFormat("0.##",[COMPLICATION.RANGED_VALUE_VALUE])')
        ]:
            c=N(slot,'Complication',type=kind)
            t=N(c,'PartText',x=0,y=0,width=60,height=20)
            t=N(t,'Text',align='CENTER',maxLines=1,ellipsis='TRUE')
            f=N(t,'Font',family='SYNC_TO_DEVICE',size=13,color='[CONFIGURATION.palette.1]')
            t=N(f,'Template')
            t.text='%s'
            N(t,'Parameter',expression=expression)
        c=N(slot,'Complication',type='MONOCHROMATIC_IMAGE')
        im=N(c,'PartImage',x=21,y=1,width=18,height=18,tintColor='[CONFIGURATION.palette.1]')
        N(im,'Image',resource='[COMPLICATION.MONOCHROMATIC_IMAGE]')
        c=N(slot,'Complication',type='EMPTY')
        N(c,'Group',name='EmptyProvider' if i==1 else f'EmptyProvider{i}',x=0,y=0,width=60,height=20,alpha=0)
    provider_slot(1,'provider',300,34)
    provider_slot(2,'provider_top_left',120,34)
    provider_slot(3,'provider_bottom_left',120,426)
    provider_slot(4,'provider_bottom_right',300,426)
    ET.indent(root,space='  ');return ET.tostring(root,encoding='unicode')+'\n'
if __name__=='__main__':(ROOT/'res/raw/watchface.xml').write_text(gen(),encoding='utf8')
