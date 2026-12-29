"""Build a small embedded set of outlines for the portable player."""
from fontTools.varLib.instancer import instantiateVariableFont
import runpy
from pathlib import Path
base=Path(__file__).resolve().parent
runpy.run_path(str(base/'fetch-fonts.py'))
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
import json,sys
table = {}
for key,weight,opsz,width,rond in [("text",720,22,102,55),("main",1000,60,115,89)]:
    chars="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    face = TTFont(base/"fonts"/"GoogleSansFlex.ttf")
    face=instantiateVariableFont(face,{"opsz":opsz,"wght":weight,"ROND":rond,"wdth":width,"slnt":0})
    gs = face.getGlyphSet()
    outlines = {}
    for c in sorted(set(chars)):
        item = gs[face.getBestCmap()[ord(c)]]
        pen = SVGPathPen(gs)
        bounds = BoundsPen(gs)
        item.draw(pen)
        item.draw(bounds)
        outlines[c] = [pen.getCommands(), bounds.bounds or [0,0,0,0], item.width]
    print(key, face['OS/2'].usWeightClass, face['name'].getDebugName(5))
    table[key] = outlines
Path(__file__).with_name('letters.json').write_text(json.dumps(table, separators=(',',':')))
