"""Rebuild the supplied Roboto outline subset. See original OFL notice."""
import json,sys
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.svgLib.path import parse_path
P=Path(sys.argv[1]); data=json.loads((P/'source/concept/letters.json').read_text())['regular']
out=P/'res/font';out.mkdir(parents=True,exist_ok=True)
glyphs={'.notdef':TTGlyphPen(None).glyph()};metrics={'.notdef':(500,0)};cmap={}
for c,(d,b,advance) in data.items():
 n='uni%04X'%ord(c);cmap[ord(c)]=n;pen=TTGlyphPen(None)
 if d:parse_path(d,Cu2QuPen(pen,max_err=1.0,reverse_direction=False))
 glyphs[n]=pen.glyph();metrics[n]=(round(advance),round(b[0]))
fb=FontBuilder(2048,isTTF=True);fb.setupGlyphOrder(list(glyphs));fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=1900,descent=-500)
fb.setupNameTable({'familyName':'Skyfold Outline','styleName':'Regular','uniqueFontIdentifier':'Skyfold Outline Regular','fullName':'Skyfold Outline Regular','psName':'SkyfoldOutline-Regular','copyright':'Copyright 2011 The Roboto Project Authors; licensed under SIL OFL 1.1.'})
fb.setupOS2(sTypoAscender=1900,sTypoDescender=-500,usWinAscent=1900,usWinDescent=500);fb.setupPost()
fb.save(out/'skyfold_regular.ttf')
