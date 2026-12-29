# Subset the existing licensed Plex Mono glyph outlines for the terminal date.
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.svgLib.path import parse_path
from pathlib import Path
import json
r=Path(__file__).parent;raw=json.loads((r/'data/letters.json').read_text())['plex'];chars={ord(k):f'u{ord(k):04x}' for k in raw};chars[32]='space';order=['.notdef']+list(chars.values());glyphs={};metrics={}
for name in order:
 p=TTGlyphPen(None);ch=next((chr(k) for k,v in chars.items() if v==name),'')
 if ch in raw:
  data=raw[ch];parse_path(data[0],Cu2QuPen(p,1.0,reverse_direction=True));metrics[name]=(data[2],data[1][0])
 else: metrics[name]=(600,0)
 glyphs[name]=p.glyph()
f=FontBuilder(1000,isTTF=True);f.setupGlyphOrder(order);f.setupCharacterMap(chars);f.setupGlyf(glyphs);f.setupHorizontalMetrics(metrics);f.setupHorizontalHeader(ascent=900,descent=-200);f.setupNameTable({'familyName':'Downlink Terminal','styleName':'Regular','uniqueFontIdentifier':'Downlink Terminal','fullName':'Downlink Terminal','psName':'DownlinkTerminal'});f.setupOS2(sTypoAscender=900,sTypoDescender=-200,usWinAscent=900,usWinDescent=200);f.setupPost();f.save(r.parent/'res/font/terminal.ttf')
