"""Extract compatible quadratic masters and exact signed areas for the ten numerals."""
import json, runpy
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.areaPen import AreaPen
base=Path(__file__).resolve().parent
runpy.run_path(str(base/'fetch-fonts.py'))
font=TTFont(base/'fonts'/'Inter.ttf')
class Curves(BasePen):
    def __init__(self):
        super().__init__(None)
        self.cmd=[]
        self.xy=[]
    def point(self,c,*points):
        self.cmd.append(c)
        self.xy.extend(round(x,4) for p in points for x in p)
    def _moveTo(self,p): self.point('M',p)
    def _lineTo(self,p): self.point('L',p)
    def _qCurveToOne(self,p,q): self.point('Q',p,q)
    def _closePath(self): self.point('Z')
data=[dict(m=[]) for _ in range(10)]
for weight in range(150,901,50):
    face=font.getGlyphSet(location={'wght':weight,'opsz':32})
    for digit,rec in enumerate(data):
        glyph=face[font.getBestCmap()[48+digit]]
        pen=Curves()
        bounds=BoundsPen(face)
        area=AreaPen(face)
        for target in (pen,bounds,area): glyph.draw(target)
        l,b,r,t=bounds.bounds
        width,height=r-l,t-b
        points=[round(((v-l)/width if not i%2 else (t-v)/height),7) for i,v in enumerate(pen.xy)]
        cmd=''.join(pen.cmd)
        if digit==4:
            # Inter's 4 overlaps its stem. Unite the bars before measuring area
            # so that both echo strokes and the thin ambient outline are clean.
            assert cmd=="MLLLLLLLLLZMLLLLLZ"
            p=list(zip(points[::2],points[1::2]))
            left,right=p[10][0],p[14][0]
            top,bot=p[8][1],p[9][1]
            outer=[p[0],p[1],p[2],(right,0),(right,top),p[8],p[9],(right,bot),p[15],p[10],(left,bot)]
            inner=[p[5],p[6],p[7],(left,top),(left,p[5][1])]
            cmd='M'+'L'*(len(outer)-1)+'ZM'+'L'*(len(inner)-1)+'Z'
            points=[v for pt in outer+inner for v in pt]
        assert rec.setdefault('cmd',cmd)==cmd
        rec['m'].append(dict(points=points))

def normalized_area(cmd,coords):
    pen=AreaPen(None)
    pts=iter(zip(coords[::2],coords[1::2]))
    for c in cmd:
        if c=='M':pen.moveTo(next(pts))
        elif c=='L':pen.lineTo(next(pts))
        elif c=='Q':pen.qCurveTo(next(pts),next(pts))
        elif c=='Z':pen.closePath()
    return abs(pen.value)
for rec in data:
    for k,m in enumerate(rec['m']):
        m['area']=round(normalized_area(rec['cmd'],m['points']),10)
        if k+1<len(rec['m']):
            following=rec['m'][k+1]
            mid=[(a+b)*.5 for a,b in zip(m['points'],following['points'])]
            m['mid']=round(normalized_area(rec['cmd'],mid),10)
(base/'digits.json').write_text(json.dumps(data,separators=(',',':')))
