"""Derive OFL font instances, retain attribution and generate outline metrics for proofs."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools import subset
from pathlib import Path
import json

styles={'soft':(650,109,78,68),'clock':(575,98,70,38),'lower':(620,100,25,35),'tiny':(630,103,18,20),'night':(310,98,70,28)}
text='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ%:-'
out={}
for style,(weight,width,optical,radius) in styles.items():
    f=TTFont('fonts/GoogleSansFlex.ttf')
    sub=subset.Subsetter()
    sub.populate(text=text+' .–')
    sub.subset(f)
    instantiateVariableFont(f,{'wght':weight,'wdth':width,'opsz':optical,'ROND':radius,'slnt':0},inplace=True)
    name='Quartet '+style.capitalize()
    for record in f['name'].names:
        target={1:name,2:'Regular',3:name+' Regular 1.0',4:name+' Regular',6:name.replace(' ','')+'-Regular',16:name,17:'Regular',25:name.replace(' ','')}.get(record.nameID)
        if target:record.string=target.encode(record.getEncoding())
    f['OS/2'].usWeightClass=400
    out[style]={}
    glyphs=f.getGlyphSet()
    for char in text:
        glyph=glyphs[f.getBestCmap()[ord(char)]]
        p=SVGPathPen(glyphs)
        b=BoundsPen(glyphs)
        glyph.draw(p)
        glyph.draw(b)
        out[style][char]=[p.getCommands(),b.bounds,glyph.width]
    for face in ('Daylight','Folio','Sling','Orbit'):
        f.save(face+'/res/font/q_'+style+'.ttf')
Path('tools/outlines.json').write_text(json.dumps(out))
