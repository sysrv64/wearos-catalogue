"""Cache just the needed Barlow Condensed outlines. See OFL.txt."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
import json,sys
table = {}
for file, key, chars in zip(sys.argv[1:], ["regular","bold"], ['ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ', "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "]):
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
assert len(table)==2, "Pass Barlow Condensed Regular and Bold."
Path(__file__).with_name('letters.json').write_text(json.dumps(table, separators=(',',':')))
