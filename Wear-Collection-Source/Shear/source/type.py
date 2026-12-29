"""Extract paths for the dial from Google Sans Flex. See OFL.txt."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools import subset
from pathlib import Path
import sys,json

class PathPen(BasePen):
    """Store absolute commands so the two masters have matching vertices."""
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.tokens = []

    def push(self, command, *points):
        self.tokens.append(command)
        self.tokens.extend(round(x, 3) for pt in points for x in pt)

    def _moveTo(self, point):
        self.push("M", point)

    def _lineTo(self, point):
        self.push("L", point)

    def _qCurveToOne(self, p, q):
        self.push("Q", p, q)

    def _curveToOne(self, p, q, r):
        self.push("C", p, q, r)

    def _closePath(self):
        self.push("Z")


styles={'hour':(780,98,78,0),'minute':(555,99,28,0),'fine':(245,98,78,0)}
text='0123456789H'
table={}
for key,(weight,width,optical,radius) in styles.items():
    f=TTFont(sys.argv[1])
    sub=subset.Subsetter()
    sub.populate(text=text)
    sub.subset(f)
    axes={'wght':weight,'wdth':width,'opsz':optical,'ROND':radius,'slnt':0}
    instantiateVariableFont(f,{a.axisTag:axes[a.axisTag] for a in f['fvar'].axes},inplace=True)
    gs=f.getGlyphSet()
    chars={}
    for c in text:
        item=gs[f.getBestCmap()[ord(c)]]
        pen=PathPen(gs)
        bounds=BoundsPen(gs)
        item.draw(pen)
        item.draw(bounds)
        chars[c]=[pen.tokens,bounds.bounds or [0,0,0,0],item.width]
    print(key,chars['H'][1])
    table[key]=chars
Path(__file__).with_name('letters.json').write_text(json.dumps(table,separators=(',',':')))
