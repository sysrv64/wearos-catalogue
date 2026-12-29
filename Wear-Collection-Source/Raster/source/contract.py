#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate explicit Verity assertions for native glyph selection and scan geometry."""
from pathlib import Path
import math,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
r=ET.Element('WffContract',version='1')
def N(p,tag,**a):return ET.SubElement(p,tag,{k:str(v) for k,v in a.items()})
def res(p,id,name,keys):N(p,'Resources',id=id,select=f'//Group[@name="{name}"]//Image',equals=' '.join(keys))
def vis(p,id,name,count):N(p,'Visible',id=id,select=f'//Group[@name="{name}"]',count=count)
def attr(p,id,sel,target,val):N(p,'Attribute',id=id,select=sel,target=target,equals=val,epsilon='0.00001')
def scenario(id,mode,h,m,s,day,week,frac=0,palette='original',metadata=False):
    p=N(r,'Scenario',id=id,mode=mode,time='metadata' if metadata else f'{h:02d}:{m:02d}:{s:02d}.{round(frac*1000):03d}')
    for key,val in [('DAY',day),('DAY_OF_WEEK',week),('SECOND_MILLISECOND',s+frac)]:N(p,'Set',name=key,type='number',value=val)
    N(p,'Set',name='CONFIGURATION.palette',type='string',value=palette)
    digits=f'{h:02d}{m:02d}'
    amb=mode=='AMBIENT';cal='CalendarAmbient' if amb else 'CalendarActive'
    vis(p,'scanner','ScanLine',0 if amb else 1);vis(p,'active','Active',0 if amb else 1);vis(p,'outline','AmbientOutline',1 if amb else 0)
    vis(p,'seconds-visible','Seconds',0 if amb else 1)
    res(p,'calendar',cal,[f'ras_weekday_{week}',f'ras_date_tens_{day//10}',f'ras_date_ones_{day%10}'])
    if amb:res(p,'ambient-glyphs','AmbientOutline',[f'ras_outline_{i}' for i in digits])
    else:
        res(p,'dot-glyphs','DotMatrix',[f'ras_dot_{i}' for i in digits])
        res(p,'solid-glyphs','SolidGlyphs',[f'ras_solid_{i}' for i in digits])
        N(p,'TextValue',id='seconds',select='//Group[@name="Seconds"]//BitmapFont/Template',equals=f'{s:02d}')
        cut=69+342*(s+frac)/60;chord=math.sqrt(217**2-(cut-240)**2)
        attr(p,'scanner-y','//PartDraw[@name="ScannerStroke"]/Line','startY',cut)
        attr(p,'scanner-start','//PartDraw[@name="ScannerStroke"]/Line','startX',240-chord)
        attr(p,'scanner-end','//PartDraw[@name="ScannerStroke"]/Line','endX',240+chord)
        attr(p,'dot-mask-y','//PartDraw[@name="DotClip"]/Rectangle','y',cut+4)
        attr(p,'dot-mask-height','//PartDraw[@name="DotClip"]/Rectangle','height',480-(cut+4))
        attr(p,'solid-mask-height','//PartDraw[@name="SolidClip"]/Rectangle','height',cut-4)
for i in range(60):scenario('second-'+str(i),'ACTIVE',i%24,i,i,1+i%31,1+i%7,palette=['original','snow','acid'][i%3])
for i in range(31):scenario('aod-day-'+str(i+1),'AMBIENT',i%24,i,59,i+1,1+i%7,palette=['original','snow','acid'][i%3])
scenario('approved-preview','PREVIEW',20,48,30,28,2,metadata=True)
scenario('fractional-scan','ACTIVE',20,48,15,28,2,frac=.5)
scenario('pre-rollover','ACTIVE',23,59,59,31,5,frac=.999)
scenario('midnight-rollover','ACTIVE',0,0,0,1,6)
ET.indent(r,space='  ');(ROOT/'compatibility/raster-contract.xml').write_text(ET.tostring(r,encoding='unicode')+'\n')
