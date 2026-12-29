"""Cache just the needed Google Sans outlines. See OFL.txt."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
import json,sys
table = {}
for file, key, chars in zip(sys.argv[1:], ['regular','medium'], ['0123456789H:', '0123456789H: minNowLeaveWaGlk']):
    face = TTFont(file)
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
assert len(table)==2, "Pass Google Sans Regular and Medium as the two arguments."
Path(__file__).with_name('letters.json').write_text(json.dumps(table, separators=(',',':')))
