"""Extract paths for the dial from Google Sans Flex and Code. See OFL*.txt."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools import subset
from pathlib import Path
import sys,json

styles={'code':(615,100,18,0),'index':(640,94,27,18),'lens':(660,95,40,26),'small':(625,92,20,14)}
text='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ°:%- '
table={}
for key,(weight,width,optical,radius) in styles.items():
    f=TTFont(sys.argv[2 if key=='code' else 1])
    sub=subset.Subsetter()
    sub.populate(text=text)
    sub.subset(f)
    axes={'wght':weight,'wdth':width,'opsz':optical,'ROND':radius,'slnt':0}
    instantiateVariableFont(f,{a.axisTag:axes[a.axisTag] for a in f['fvar'].axes},inplace=True)
    gs=f.getGlyphSet()
    chars={}
    for c in text:
        item=gs[f.getBestCmap()[ord(c)]]
        pen=SVGPathPen(gs)
        bounds=BoundsPen(gs)
        item.draw(pen)
        item.draw(bounds)
        chars[c]=[pen.getCommands(),bounds.bounds or [0,0,0,0],item.width]
    print(key,chars['H'][1])
    table[key]=chars
Path(__file__).with_name('letters.json').write_text(json.dumps(table,separators=(',',':')))
