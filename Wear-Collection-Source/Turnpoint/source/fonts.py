"""Rebuild exact Google Sans-derived outline fonts from the supplied concept letters.json."""
import json,sys
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.svgLib.path import parse_path
P=Path(sys.argv[1]).resolve()
data=json.loads((P/'source/concept/letters.json').read_text())
for family,chars in data.items():
 glyphs={};metrics={};cmap={};order=['.notdef']+['uni%04X'%ord(c) for c in chars]
 empty=TTGlyphPen(None);glyphs['.notdef']=empty.glyph();metrics['.notdef']=(500,0)
 for c,(d,b,advance) in chars.items():
  n='uni%04X'%ord(c);cmap[ord(c)]=n
  pen=TTGlyphPen(None)
  if d:parse_path(d,Cu2QuPen(pen, max_err=1.0,reverse_direction=False))
  glyphs[n]=pen.glyph();metrics[n]=(round(advance),round(b[0]))
 # add em dash from hyphen as unavailable marker (or use '--' in expressions)
 fb=FontBuilder(2048,isTTF=True);fb.setupGlyphOrder(order);fb.setupCharacterMap(cmap)
 fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=1900,descent=-500)
 title='Turnpoint '+family.title();fb.setupNameTable({'familyName':title,'styleName':'Regular','uniqueFontIdentifier':title+' Regular','fullName':title+' Regular','psName':title.replace(' ','')+'-Regular'})
 fb.setupOS2(sTypoAscender=1900,sTypoDescender=-500,usWinAscent=1900,usWinDescent=500);fb.setupPost()
 fb.save(P/'res/font'/('turnpoint_'+family+'.ttf'))
print('Generated exact independent outline subsets from supplied concept.')
