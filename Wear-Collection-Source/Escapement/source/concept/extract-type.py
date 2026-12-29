#!/usr/bin/env python3
"""Extract the deliberately small vector type subset used by Torque."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
import sys, hashlib
p = Path(sys.argv[1])
expected = 'a9ac770798857d5e8ac593ced42b22e40a7c08cec98319f92b0eccc2783a77ba'
if hashlib.sha256(p.read_bytes()).hexdigest() != expected: raise SystemExit('Wrong source font')
fonts = [
    ('dial', dict(wght=590,wdth=92,opsz=46,ROND=12,slnt=0)),
    ('small',dict(wght=555,wdth=96,opsz=18,ROND=14,slnt=0)),
    ('date',dict(wght=650,wdth=91,opsz=32,ROND=16,slnt=0))
]
print('/* Derived Google Sans Flex vector outlines, SIL OFL 1.1. See ../licenses. */')
print('#pragma once\nstruct Glyph { char ch; const char* path; double l,b,r,t,adv; };')
for name,axes in fonts:
    f=instantiateVariableFont(TTFont(p),axes)
    gs=f.getGlyphSet()
    print('static const Glyph '+name+'[] = {')
    for ch in '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ%-:':
        g=gs[f.getBestCmap()[ord(ch)]]
        a=SVGPathPen(gs); b=BoundsPen(gs);g.draw(a);g.draw(b)
        print("{'%s', R\"T(%s)T\", %s, %s, %s, %s, %s},"%(ch,a.getCommands(),*b.bounds,g.width))
    print('};')
